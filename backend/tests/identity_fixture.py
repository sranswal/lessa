"""Test-only GoTrue contract double. No network, mail, or external credentials."""
import base64
import hashlib
import hmac
import json
import secrets
import time
from uuid import uuid4

import jwt
from fastapi import HTTPException
from app.identity_provider import ProviderError, Supabase


def segment(data):
    return base64.urlsafe_b64encode(data).decode().rstrip('=')


class FixtureProvider(Supabase):
    def __init__(self):
        self.issuer = 'http://127.0.0.1:54321/auth/v1'
        self.secret = secrets.token_bytes(32)
        self.users = {}
        self.mail = {}
        self.refresh_tokens = {}
        self.refreshes = 0
        self.lifetime = 3600
        self.fail_delete = False
        self.expired_mail = set()

    def verified_claims(self, access):
        return jwt.decode(access, self.secret, algorithms=['HS256'], issuer=self.issuer,
                          audience='authenticated', options={'require': ['iss', 'aud', 'sub', 'exp']})

    def issue(self, user, **claims):
        data = {'iss': self.issuer, 'sub': user['id'], 'aud': 'authenticated',
                'exp': int(time.time()) + self.lifetime, **claims}
        head = segment(b'{"alg":"HS256","typ":"JWT"}')
        token = head + '.' + segment(json.dumps(data).encode())
        signed = token + '.' + segment(hmac.digest(self.secret, token.encode(), hashlib.sha256))
        refresh = secrets.token_urlsafe(24)
        self.refresh_tokens[refresh] = user
        return {'access_token': signed, 'refresh_token': refresh}

    def find(self, subject):
        return next((user for user in self.users.values() if user['id'] == subject), None)

    def call(self, method, path, body=None, *, token=None, admin=False):
        if path == '/user' and method == 'GET':
            try:
                unsigned, signature = token.rsplit('.', 1)
                expected = segment(hmac.digest(self.secret, unsigned.encode(), hashlib.sha256))
                if not hmac.compare_digest(expected, signature):
                    raise ValueError()
                part = unsigned.split('.')[1]
                claims = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))
                user = self.find(claims['sub'])
            except (ValueError, KeyError, TypeError, AttributeError):
                raise ProviderError(401) from None
            if not user or claims['exp'] <= time.time():
                raise ProviderError(401)
            return {'id': user['id'], 'email': user['email'],
                    'email_confirmed_at': 'fixture' if user['confirmed'] else None}
        raise AssertionError(f'Unexpected transport call: {method} {path}')

    def signup(self, email, password):
        if not email.endswith('@fixture.test'):
            raise ProviderError(422)
        if email in self.users:
            return
        self.users[email] = {'id': str(uuid4()), 'email': email, 'password': password, 'confirmed': False}
        self.mail[email] = (secrets.token_urlsafe(24), 'email')

    def recover(self, email):
        if email in self.users:
            self.mail[email] = (secrets.token_urlsafe(24), 'recovery')

    def resend(self, email):
        if email in self.users and not self.users[email]['confirmed']:
            self.mail[email] = (secrets.token_urlsafe(24), 'email')

    def verify_email(self, token_hash, purpose):
        if token_hash in self.expired_mail:
            raise ProviderError(410)
        email = next((key for key, entry in self.mail.items() if entry == (token_hash, purpose)), None)
        if not email:
            raise ProviderError(401)
        self.mail.pop(email)
        user = self.users[email]
        user['confirmed'] = True
        return self.issue(user)

    def password(self, email, password):
        user = self.users.get(email)
        if not user or not user['confirmed'] or user['password'] != password:
            raise ProviderError(401)
        return self.issue(user)

    def refresh(self, token):
        user = self.refresh_tokens.pop(token, None)
        if not user or not self.find(user['id']):
            raise ProviderError(401)
        self.refreshes += 1
        return self.issue(user)

    def revoke(self, access):
        self.call('GET', '/user', token=access)

    def reset(self, access, password):
        current = self.call('GET', '/user', token=access)
        self.users[current['email']]['password'] = password
        self.refresh_tokens = {key: user for key, user in self.refresh_tokens.items() if user['id'] != current['id']}

    def delete(self, subject):
        if self.fail_delete:
            raise ProviderError(503)
        user = self.find(subject)
        if user:
            self.users.pop(user['email'])
            self.mail.pop(user['email'], None)
            self.refresh_tokens = {key: value for key, value in self.refresh_tokens.items() if value['id'] != subject}

    def browser_mail(self, email: str):
        if email not in self.mail:
            raise HTTPException(404)
        token_hash, purpose = self.mail[email]
        return {'token_hash': token_hash, 'type': purpose}


def install(app, service):
    from app import identity
    identity.provider = lambda: service
    app.add_api_route('/api/fixture/mail', service.browser_mail, methods=['GET'], include_in_schema=False)
