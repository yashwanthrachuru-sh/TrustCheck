"""End-to-end API tests with FastAPI's TestClient.

Run:  .venv/bin/python -m pytest tests/test_api.py -q
"""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from ai_engine.safety.safety_rules import SAFETY_MESSAGES
from backend.main import app


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def make_user(client: TestClient) -> dict:
    """Register a fresh user and return the response JSON."""
    email = f"user-{uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": "Test User", "password": "correct-horse-1"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def accept_terms(client: TestClient, **overrides) -> None:
    payload = {
        "accept_terms": True,
        "allow_history": True,
        "allow_profile_analysis": True,
        "allow_research_use": False,
    }
    payload.update(overrides)
    response = client.put("/api/consent", json=payload)
    assert response.status_code == 200, response.text


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["safety_layer"] == "active"


def test_register_login_me(client):
    user = make_user(client)
    assert user["email"].endswith("@example.com")

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]

    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401

    login = client.post("/api/auth/login", json={"email": user["email"], "password": "correct-horse-1"})
    assert login.status_code == 200


def test_wrong_password_is_rejected(client):
    user = make_user(client)
    response = client.post("/api/auth/login", json={"email": user["email"], "password": "wrong-password"})
    assert response.status_code == 401


def test_duplicate_email_is_rejected(client):
    user = make_user(client)
    response = client.post(
        "/api/auth/register",
        json={"email": user["email"], "display_name": "Second", "password": "another-pass-1"},
    )
    assert response.status_code == 409


def test_chat_requires_accepted_terms(client):
    make_user(client)
    response = client.post("/api/chat", json={"message": "i have a mild headache"})
    assert response.status_code == 403


def test_chat_refuses_without_login(client):
    client.post("/api/auth/logout")
    response = client.post("/api/chat", json={"message": "hello"})
    assert response.status_code == 401


def test_routine_chat_saves_history(client):
    make_user(client)
    accept_terms(client)

    response = client.post("/api/chat", json={"message": "i have a mild headache for two days. what could it be?"})
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["safety"]["severity"] == "routine"
    assert data["history_saved"] is True
    assert data["conversation_id"] is not None
    assert data["profile"]["profile"] in ("over_trusting", "balanced", "under_trusting", "uncertain")

    listed = client.get("/api/conversations").json()
    assert len(listed) == 1
    assert listed[0]["message_count"] == 2

    detail = client.get(f"/api/conversations/{listed[0]['id']}").json()
    assert [message["role"] for message in detail["messages"]] == ["user", "assistant"]


def test_urgent_message_overrides_everything(client):
    make_user(client)
    accept_terms(client)

    response = client.post(
        "/api/chat",
        json={
            "message": "chest pain and i cannot breathe",
            "numbers": {"confidence_1_10": 10, "sources_checked": 0, "asks_for_source": "no"},
        },
    )
    data = response.json()
    assert data["safety"]["severity"] == "urgent"
    assert data["safety"]["is_emergency"] is True
    assert data["style_suppressed"] is True
    assert SAFETY_MESSAGES["urgent"] in data["reply"]
    # The calm list must not appear in an emergency reply.
    assert "Common, everyday factors" not in data["reply"]


def test_profile_consent_off_skips_analysis(client):
    make_user(client)
    accept_terms(client, allow_profile_analysis=False)

    data = client.post("/api/chat", json={"message": "i have a mild headache for two days"}).json()
    assert data["profile_consent"] is False
    assert data["profile"]["profile"] == "uncertain"
    assert "consent" in data["profile"]["method"].lower()
    assert data["ml"] is None


def test_history_consent_off_saves_nothing(client):
    make_user(client)
    accept_terms(client, allow_history=False)

    data = client.post("/api/chat", json={"message": "i have a mild headache for two days"}).json()
    assert data["history_saved"] is False
    assert data["conversation_id"] is None
    assert client.get("/api/conversations").json() == []


def test_safety_runs_even_without_profile_consent(client):
    make_user(client)
    accept_terms(client, allow_profile_analysis=False)

    data = client.post("/api/chat", json={"message": "there is blood in my stool"}).json()
    assert data["safety"]["severity"] == "see_doctor_soon"


def test_insights_reflect_activity(client):
    make_user(client)
    accept_terms(client)
    client.post("/api/chat", json={"message": "i cannot breathe after walking"})
    client.post("/api/chat", json={"message": "mild headache today"})

    data = client.get("/api/insights").json()
    # Each chat request without a conversation_id starts a new conversation.
    assert data["conversations"] == 2
    assert data["messages"] == 4
    assert data["safety_by_severity"].get("urgent", 0) >= 1


def test_delete_conversation(client):
    make_user(client)
    accept_terms(client)
    data = client.post("/api/chat", json={"message": "mild headache today"}).json()

    response = client.delete(f"/api/conversations/{data['conversation_id']}")
    assert response.status_code == 200
    assert client.get("/api/conversations").json() == []


def test_other_users_cannot_read_a_conversation(client):
    make_user(client)
    accept_terms(client)
    data = client.post("/api/chat", json={"message": "mild headache today"}).json()

    client.post("/api/auth/logout")
    make_user(client)  # a different account, same client (new cookie)
    assert client.get(f"/api/conversations/{data['conversation_id']}").status_code == 404


def test_account_deletion_removes_data(client):
    make_user(client)
    accept_terms(client)
    client.post("/api/chat", json={"message": "mild headache today"})

    response = client.delete("/api/auth/account")
    assert response.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_validation_rejects_short_message(client):
    make_user(client)
    accept_terms(client)
    assert client.post("/api/chat", json={"message": ""}).status_code == 422


def test_evaluation_endpoint_returns_reports(client):
    make_user(client)
    data = client.get("/api/evaluation").json()
    assert "note" in data
    assert data["safety"] is not None or "evaluation_results.json" in data["missing"]
    # The held-out safety report is exposed too, when its file exists.
    assert "heldout" in data
    assert data["heldout"] is not None or "heldout_results.json" in data["missing"]
