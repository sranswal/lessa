import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app.identity_provider import ProviderError, Supabase, signing_keys


def test_jwks_rotation_requires_valid_project_signature(monkeypatch):
    project = 'https://identity.example.invalid'
    monkeypatch.setenv('SUPABASE_URL', project)
    monkeypatch.setenv('SUPABASE_PUBLISHABLE_KEY', 'test-only')
    monkeypatch.delenv('SUPABASE_JWKS_URL', raising=False)
    service = Supabase()
    keys = [ec.generate_private_key(ec.SECP256R1()) for _ in range(2)]
    public = []
    for index, key in enumerate(keys):
        jwk = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
        public.append({**jwk, 'kid': str(index), 'alg': 'ES256', 'use': 'sig'})
    requests = []

    def respond(*args, **kwargs):
        requests.append(True)
        return {'keys': [public[min(len(requests) - 1, 1)]]}

    monkeypatch.setattr(jwt.PyJWKClient, 'fetch_data', respond)
    monkeypatch.setattr(service, 'call', lambda *_args, **_kwargs:
                        {'id': 'synthetic-user', 'email_confirmed_at': 'confirmed', 'email': 'test@example.invalid'})
    signing_keys.cache_clear()
    try:
        claims = {'sub': 'synthetic-user', 'iss': service.issuer, 'aud': 'authenticated',
                  'exp': int(time.time()) + 60}
        for index, key in enumerate(keys):
            token = jwt.encode(claims, key, algorithm='ES256', headers={'kid': str(index)})
            assert service.identity({'access_token': token, 'refresh_token': 'fixture'})[0] == claims['sub']
        assert len(requests) == 2
        forged = jwt.encode(claims, keys[0], algorithm='ES256', headers={'kid': '1'})
        with pytest.raises(ProviderError):
            service.identity({'access_token': forged, 'refresh_token': 'fixture'})
        issued = int(time.time())
        for changes, accepted in (({'iat': issued + 2}, True), ({'nbf': issued + 20}, False),
                                  ({'exp': issued - 1}, False)):
            token = jwt.encode({**claims, **changes}, keys[1], algorithm='ES256', headers={'kid': '1'})
            credentials = {'access_token': token, 'refresh_token': 'fixture'}
            if accepted:
                assert service.identity(credentials)[0] == claims['sub']
            else:
                with pytest.raises(ProviderError):
                    service.identity(credentials)
    finally:
        signing_keys.cache_clear()
