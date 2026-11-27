from datetime import timedelta

import pytest
from jose import jwt

from app import auth
from tests.conftest import PASSWORD, login, register


# --- health -----------------------------------------------------------------

def test_health_returns_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_openapi_schema_lists_all_routers(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in ["/auth/register", "/auth/login", "/sales/upload", "/sales/summary", "/bookings/"]:
        assert path in paths


# --- password hashing and tokens -----------------------------------------------

def test_hash_is_not_plain_text():
    hashed = auth.hash_password(PASSWORD)
    assert hashed != PASSWORD
    assert hashed.startswith("$2")


def test_verify_password_accepts_correct_password():
    assert auth.verify_password(PASSWORD, auth.hash_password(PASSWORD))


def test_verify_password_rejects_wrong_password():
    assert not auth.verify_password("wrong", auth.hash_password(PASSWORD))


def test_token_contains_subject_and_expiry():
    token = auth.create_access_token({"sub": "ada@example.com"})
    payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    assert payload["sub"] == "ada@example.com"
    assert "exp" in payload


# --- register ------------------------------------------------------------------

def test_register_creates_user(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ada@example.com"
    assert body["full_name"] == "Ada Lovelace"
    assert "id" in body


def test_register_never_returns_password(client):
    body = register(client).json()
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_full_name_is_optional(client):
    r = client.post("/auth/register", json={"email": "x@example.com", "password": PASSWORD})
    assert r.status_code == 201
    assert r.json()["full_name"] is None


def test_register_duplicate_email_is_rejected(client):
    register(client)
    r = register(client)
    assert r.status_code == 400
    assert r.json()["detail"] == "Email already registered"


@pytest.mark.parametrize("email", ["not-an-email", "missing-at.example.com", "@example.com", ""])
def test_register_rejects_invalid_email(client, email):
    r = client.post("/auth/register", json={"email": email, "password": PASSWORD})
    assert r.status_code == 422


def test_register_requires_password(client):
    r = client.post("/auth/register", json={"email": "ada@example.com"})
    assert r.status_code == 422


# --- login ---------------------------------------------------------------------

def test_login_returns_bearer_token(client):
    register(client)
    r = login(client)
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_login_wrong_password(client):
    register(client)
    r = login(client, password="wrong-password")
    assert r.status_code == 401


def test_login_unknown_user(client):
    r = login(client, email="nobody@example.com")
    assert r.status_code == 401


# --- protected endpoints ---------------------------------------------------------

PROTECTED = [
    ("get", "/sales/summary"),
    ("get", "/sales/records"),
    ("post", "/sales/upload"),
    ("get", "/bookings/"),
    ("post", "/bookings/"),
    ("delete", "/bookings/1"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_protected_endpoints_need_a_token(client, method, path):
    r = getattr(client, method)(path)
    assert r.status_code == 401


@pytest.mark.parametrize("method,path", PROTECTED[:4])
def test_protected_endpoints_reject_a_forged_token(client, method, path):
    forged = jwt.encode({"sub": "ada@example.com"}, "not-the-real-secret", algorithm="HS256")
    r = getattr(client, method)(path, headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_expired_token_is_rejected(client):
    register(client)
    token = auth.create_access_token({"sub": "ada@example.com"}, expires_delta=timedelta(seconds=-1))
    r = client.get("/bookings/", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_token_for_unknown_user_is_rejected(client):
    token = auth.create_access_token({"sub": "ghost@example.com"})
    r = client.get("/bookings/", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_token_without_subject_is_rejected(client):
    token = auth.create_access_token({"role": "admin"})
    r = client.get("/bookings/", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
