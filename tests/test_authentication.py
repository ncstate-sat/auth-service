import os

import pytest
from fastapi.testclient import TestClient
from main import app
from models.Account import Account
from models.Token import Token


client = TestClient(app)
os.environ["JWT_SECRET"] = "TEST_SECRET"

EMAIL = 'user@university.edu'
EXPIRED_JWT = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE2Njg3MDU2NzMsImVtYWlsIj"
    "oibG1lbmFAbmNzdS5lZHUiLCJjYW1wdXNfaWQiOiIwMDExMzI4MDgiLCJyb2xlcyI6WyJ0Z"
    "XN0X3VzZXIiXSwiYXV0aG9yaXphdGlvbnMiOnsiYXV0aDEiOnRydWUsImF1dGgyIjp0cnVl"
    "LCJhdXRoMyI6ZmFsc2UsIl9yZWFkIjpbXSwiX3dyaXRlIjpbXX19.UmLWB6Pf-hwQaHBdrg"
    "Iq662_H1ZwAT1fWBzL1sfApIo"
)
INVALID_SIGNATURE_JWT = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjQwOTk3Mzc4MDAsImVtYWlsIj"
    "oibG1lbmFAbmNzdS5lZHUiLCJjYW1wdXNfaWQiOiIwMDExMzI4MDgiLCJyb2xlcyI6WyJ0Z"
    "XN0X3VzZXIiXSwiYXV0aG9yaXphdGlvbnMiOnsiYXV0aDEiOnRydWUsImF1dGgyIjp0cnVl"
    "LCJhdXRoMyI6ZmFsc2UsInJvb3QiOnRydWUsIl9yZWFkIjpbXSwiX3dyaXRlIjpbXX19.qo"
    "4DfBZaP-rHptkcwNqh4Lcmhn14ClJ4NK1sKC499pY"
)


def test_decode_google_token(monkeypatch):
    def mock_decode_google_token(*args, **kwargs):
        return {'email': EMAIL, 'email_verified': True, 'sub': '1234567890'}

    def mock_find_by_email(*args, **kwargs):
        return Account({'email': EMAIL, 'roles': [], 'permissions': []})

    monkeypatch.setattr(Token, 'decode_google_token', mock_decode_google_token)
    monkeypatch.setattr(Account, 'find_by_email', mock_find_by_email)

    response = client.post('/google-sign-in', json={'token': 'token'})
    assert response.status_code == 200
    assert 'token' in response.json()
    assert 'refresh_token' in response.json()
    assert 'error' not in response.json()
    assert response.json()['payload']['account_type'] == 'user'
    assert Token.decode_token(response.json()['token'])['token_type'] == 'access'
    assert Token.decode_token(response.json()['refresh_token'])['token_type'] == 'refresh'


def test_decode_token():
    valid_token = Token.generate_token({'email': EMAIL})
    response = client.post(
        '/login', headers={'Authorization': 'Bearer ' + valid_token})
    assert response.status_code == 200
    assert 'email' in response.json()

    expired_response = client.post(
        '/login', headers={'Authorization': 'Bearer ' + EXPIRED_JWT})
    assert expired_response.status_code == 401
    assert 'email' not in expired_response.json()

    bad_signature_response = client.post(
        '/login', headers={'Authorization': 'Bearer ' + INVALID_SIGNATURE_JWT})
    assert bad_signature_response.status_code == 400
    assert 'email' not in expired_response.json()


@pytest.mark.parametrize('headers', [
    {},
    {'Authorization': ''},
    {'Authorization': 'Bearer'},
    {'Authorization': 'Bearer '},
    {'Authorization': 'Basic dXNlcjpwYXNz'},
])
def test_login_rejects_a_missing_or_malformed_authorization_header(headers):
    response = client.post('/login', headers=headers)

    assert response.status_code == 401
    assert response.headers['WWW-Authenticate'] == 'Bearer'


@pytest.mark.parametrize('token', ['garbage', 'not.a.jwt', 'a.b.c.d'])
def test_login_rejects_a_malformed_token(token):
    response = client.post('/login', headers={'Authorization': f'Bearer {token}'})

    assert response.status_code == 401


def test_refresh_token_rejects_a_malformed_token():
    response = client.post('/refresh-token', json={'token': 'garbage'})

    assert response.status_code == 401
    assert 'token' not in response.json()


def test_login_accepts_a_lowercase_bearer_scheme():
    token = Token.generate_token({'email': EMAIL})

    response = client.post('/login', headers={'Authorization': f'bearer {token}'})

    assert response.status_code == 200


def test_refresh_token(monkeypatch):
    def mock_find_by_email(*args, **kwargs):
        return Account({'email': EMAIL, 'roles': [], 'permissions': []})

    monkeypatch.setattr(Account, 'find_by_email', mock_find_by_email)

    refresh_token = Token.generate_refresh_token(EMAIL)

    response = client.post('/refresh-token',
                           json={'token': refresh_token})
    assert response.status_code == 200
    assert 'token' in response.json()
    assert 'refresh_token' in response.json()

    response = client.post('/refresh-token',
                           json={'token': EXPIRED_JWT})
    assert response.status_code == 401
    assert 'token' not in response.json()
    assert 'refresh_token' not in response.json()

    response = client.post('/refresh-token',
                           json={'token': INVALID_SIGNATURE_JWT})
    assert response.status_code == 400
    assert 'token' not in response.json()
    assert 'refresh_token' not in response.json()
