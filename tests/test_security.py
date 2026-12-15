"""Security tests: headers, origins, rate limits, tokens, cookies and ownership."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend import rate_limit
from backend.main import app
from backend.security import create_token, hash_password, read_token, verify_password
from tests.test_api import accept_terms, make_user


@pytest.fixture(autouse=True)
def clean_rate_limits():
    rate_limit.reset()
    yield
    rate_limit.reset()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_security_headers_present(client):
    response = client.get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp


def test_cross_site_state_changing_request_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        headers={"Origin": "https://evil.example"},
        json={
            "email": f"evil-{uuid4().hex[:8]}@example.com",
            "display_name": "Bad Origin",
            "password": "correct-horse-1",
        },
    )
    assert response.status_code == 403
    assert "origin" in response.json()["detail"].lower()


def test_same_origin_request_is_allowed(client):
    response = client.post(
        "/api/auth/register",
        headers={"Origin": "http://testserver"},
        json={
            "email": f"same-{uuid4().hex[:8]}@example.com",
            "display_name": "Same Origin",
            "password": "correct-horse-1",
        },
    )
    assert response.status_code == 201


def test_cross_site_delete_is_rejected_even_when_signed_in(client):
    make_user(client)
    accept_terms(client)
    created = client.post("/api/chat", json={"message": "mild headache today"}).json()
    response = client.delete(
        f"/api/conversations/{created['conversation_id']}",
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403
    assert client.get(f"/api/conversations/{created['conversation_id']}").status_code == 200


def test_oversized_request_body_is_rejected(client):
    response = client.post(
        "/api/chat",
        content=b"x" * 1_000_001,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413


def test_auth_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_RATE_LIMIT_AUTH", "3")
    for _ in range(3):
        response = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-pass"})
        assert response.status_code == 401
    blocked = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-pass"})
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_password_hash_is_salted_and_verifies():
    first = hash_password("correct-horse-1")
    second = hash_password("correct-horse-1")
    assert first != second
    assert "correct-horse-1" not in first
    assert verify_password("correct-horse-1", first) is True
    assert verify_password("wrong-password", first) is False


def test_tampered_token_is_rejected():
    token = create_token(1)
    user_id, expiry, signature = token.split(".")
    tampered = f"{user_id}.{expiry}.{'0' * len(signature)}"
    assert read_token(tampered) is None
    assert read_token("not-a-token") is None
    assert read_token("") is None


def test_expired_token_is_rejected(monkeypatch):
    import backend.security as security

    monkeypatch.setattr(security, "SESSION_DAYS", -1)
    expired = security.create_token(1)
    assert security.read_token(expired) is None


def test_session_cookie_flags(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"cookie-{uuid4().hex[:8]}@example.com",
            "display_name": "Cookie User",
            "password": "correct-horse-1",
        },
    )
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_secure_cookie_flag_can_be_enabled(client, monkeypatch):
    import backend.routers.auth as auth_router

    monkeypatch.setattr(auth_router, "COOKIE_SECURE", True)
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"secure-{uuid4().hex[:8]}@example.com",
            "display_name": "Secure User",
            "password": "correct-horse-1",
        },
    )
    assert "secure" in response.headers["set-cookie"].lower()


def test_protected_endpoints_require_login(client):
    client.post("/api/auth/logout")
    for method, path in (
        ("get", "/api/auth/me"),
        ("get", "/api/conversations"),
        ("get", "/api/insights"),
        ("get", "/api/evaluation"),
        ("get", "/api/consent"),
        ("post", "/api/chat"),
    ):
        response = getattr(client, method)(path, json={"message": "hi"}) if method == "post" else getattr(client, method)(path)
        assert response.status_code == 401, (method, path)


def test_other_user_cannot_delete_conversation(client):
    make_user(client)
    accept_terms(client)
    created = client.post("/api/chat", json={"message": "mild headache today"}).json()
    client.post("/api/auth/logout")
    make_user(client)
    assert client.delete(f"/api/conversations/{created['conversation_id']}").status_code == 404
    assert client.get(f"/api/conversations/{created['conversation_id']}").status_code == 404


def test_login_error_does_not_reveal_whether_email_exists(client):
    make_user(client)
    missing = client.post("/api/auth/login", json={"email": "missing@example.com", "password": "wrong-pass-1"})
    existing_email = "cookie-check@example.com"
    client.post(
        "/api/auth/register",
        json={"email": existing_email, "display_name": "Exists", "password": "correct-horse-1"},
    )
    present = client.post("/api/auth/login", json={"email": existing_email, "password": "wrong-pass-1"})
    assert missing.status_code == present.status_code == 401
    assert missing.json()["detail"] == present.json()["detail"]
