"""Supabase Auth adapter. GoTrue verifies the signature and handles key rotation."""
import base64
import hashlib
import logging
import os
import time
from functools import lru_cache
from urllib.parse import urlencode, urlsplit

import httpx
import jwt


@lru_cache(maxsize=8)
def signing_keys(url):
    return jwt.PyJWKClient(url, lifespan=300, timeout=8)


class ProviderError(Exception):
    def __init__(self, status):
        self.status = status


class Supabase:
    def __init__(self):
        project = os.environ['SUPABASE_URL'].rstrip('/')
        parts = urlsplit(project)
        if (not parts.hostname or parts.username or parts.password or parts.path or parts.query
                or parts.fragment or (parts.scheme != 'https' and not
                    (parts.scheme == 'http' and parts.hostname in ('127.0.0.1', 'localhost', '::1')))):
            raise RuntimeError('Use an HTTPS Supabase project URL or a local Supabase origin.')
        self.issuer = project + '/auth/v1'
        self.key = os.environ['SUPABASE_PUBLISHABLE_KEY']
        canonical = self.issuer + '/.well-known/jwks.json'
        self.jwks_url = os.getenv('SUPABASE_JWKS_URL') or canonical
        if self.jwks_url != canonical:
            raise RuntimeError('SUPABASE_JWKS_URL must be the configured project signing-key endpoint.')

    def call(self, method, path, body=None, *, token=None, admin=False):
        key = os.getenv('SUPABASE_SECRET_KEY') if admin else self.key
        if not key:
            raise ProviderError(503)
        headers = {'apikey': key}
        if token or (admin and not key.startswith('sb_secret_')):
            headers['Authorization'] = 'Bearer ' + (token or key)
        # httpx INFO can expose callback query strings in diagnostic logs.
        logging.getLogger('httpx').setLevel(logging.WARNING)
        try:
            response = httpx.request(method, self.issuer + path, headers=headers, json=body, timeout=8)
        except httpx.RequestError:
            raise ProviderError(503) from None
        if not response.is_success:
            raise ProviderError(response.status_code)
        try:
            return response.json() if response.content else {}
        except ValueError:
            raise ProviderError(503) from None

    def password(self, email, password):
        return self.call('POST', '/token?grant_type=password', {'email': email, 'password': password})

    def refresh(self, token):
        return self.call('POST', '/token?grant_type=refresh_token', {'refresh_token': token})

    def signup(self, email, password):
        self.call('POST', '/signup', {'email': email, 'password': password})

    def recover(self, email):
        self.call('POST', '/recover', {'email': email})

    def resend(self, email):
        self.call('POST', '/resend', {'email': email, 'type': 'signup'})

    def verify_email(self, token_hash, purpose):
        return self.call('POST', '/verify', {'token_hash': token_hash, 'type': purpose})

    def google_url(self, callback, verifier):
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        return self.issuer + '/authorize?' + urlencode({
            'provider': 'google', 'redirect_to': callback,
            'code_challenge': challenge, 'code_challenge_method': 's256',
        })

    def exchange(self, code, verifier):
        return self.call('POST', '/token?grant_type=pkce', {'auth_code': code, 'code_verifier': verifier})

    def verified_claims(self, access):
        keys = signing_keys(self.jwks_url)
        key = keys.get_signing_key_from_jwt(access)
        return jwt.decode(access, key.key, algorithms=['ES256', 'RS256'], issuer=self.issuer,
                          audience='authenticated', leeway=5, options={'require': ['iss', 'aud', 'sub', 'exp']})

    def identity(self, tokens):
        try:
            access = tokens['access_token']
            refresh = tokens['refresh_token']
            claims = self.verified_claims(access)
            subject = claims['sub']
            expires = claims['exp']
            # The small iat/nbf clock tolerance must not extend token expiry.
            if (type(expires) is not int or expires <= int(time.time())
                    or not isinstance(subject, str) or not 1 <= len(subject) <= 128):
                raise ValueError()
        except jwt.PyJWKClientConnectionError:
            raise ProviderError(503) from None
        except (jwt.PyJWTError, KeyError, ValueError, TypeError, IndexError, AttributeError):
            raise ProviderError(401) from None
        # Fetch current account status rather than using email claims alone.
        user = self.call('GET', '/user', token=access)
        if user.get('id') != subject or not user.get('email_confirmed_at') or not user.get('email'):
            raise ProviderError(401)
        if not isinstance(refresh, str) or not refresh:
            raise ProviderError(401)
        return subject, user['email'], expires

    def revoke(self, access):
        self.call('POST', '/logout?scope=local', token=access)

    def reset(self, access, password):
        self.call('PUT', '/user', {'password': password}, token=access)
        try:
            self.call('POST', '/logout?scope=global', token=access)
        except ProviderError:
            # A password change may already invalidate the provider token.
            # The caller has revoked every Lessa session independently.
            pass

    def delete(self, subject):
        from urllib.parse import quote
        try:
            self.call('DELETE', '/admin/users/' + quote(subject, safe=''), admin=True)
        except ProviderError as error:
            if error.status != 404:
                raise
