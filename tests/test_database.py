"""Database tests: indexes, foreign keys, pagination, cascade deletion."""

from sqlalchemy import inspect, text
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.database import SessionLocal, engine, init_db
from backend.main import app
from backend.models import Conversation, Message, ProfileSnapshot, SafetyEvent, User
from tests.test_api import accept_terms, make_user


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_expected_indexes_exist():
    init_db()
    inspector = inspect(engine)
    conversation_indexes = {index["name"] for index in inspector.get_indexes("conversations")}
    message_indexes = {index["name"] for index in inspector.get_indexes("messages")}
    snapshot_indexes = {index["name"] for index in inspector.get_indexes("profile_snapshots")}
    event_indexes = {index["name"] for index in inspector.get_indexes("safety_events")}
    assert "ix_conversations_user_updated" in conversation_indexes
    assert "ix_messages_conversation_id_id" in message_indexes
    assert "ix_profile_snapshots_conversation_created" in snapshot_indexes
    assert "ix_safety_events_conversation_created" in event_indexes


def test_sqlite_foreign_keys_are_on():
    if engine.dialect.name != "sqlite":
        pytest.skip("SQLite-only check")
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_init_db_is_idempotent_and_keeps_existing_data(client):
    user = make_user(client)
    init_db()
    assert client.get("/api/auth/me").json()["id"] == user["id"]


def test_conversation_pagination(client):
    make_user(client)
    accept_terms(client)
    for text in ("mild headache today", "sore throat since monday", "blocked nose all day"):
        assert client.post("/api/chat", json={"message": text}).status_code == 200
    all_rows = client.get("/api/conversations").json()
    assert len(all_rows) == 3
    first_page = client.get("/api/conversations?limit=2").json()
    second_page = client.get("/api/conversations?limit=2&offset=2").json()
    assert len(first_page) == 2
    assert len(second_page) == 1
    assert client.get("/api/conversations?limit=0").status_code == 422
    assert client.get("/api/conversations?limit=500").status_code == 422
    assert client.get("/api/conversations?offset=-1").status_code == 422


def test_conversation_delete_cascades_rows(client):
    make_user(client)
    accept_terms(client)
    created = client.post("/api/chat", json={"message": "mild headache today"}).json()
    conversation_id = created["conversation_id"]
    with SessionLocal() as db:
        assert db.query(Message).filter(Message.conversation_id == conversation_id).count() >= 2
        assert db.query(ProfileSnapshot).filter(ProfileSnapshot.conversation_id == conversation_id).count() >= 1
    assert client.delete(f"/api/conversations/{conversation_id}").status_code == 200
    with SessionLocal() as db:
        assert db.query(Message).filter(Message.conversation_id == conversation_id).count() == 0
        assert db.query(ProfileSnapshot).filter(ProfileSnapshot.conversation_id == conversation_id).count() == 0
        assert db.query(SafetyEvent).filter(SafetyEvent.conversation_id == conversation_id).count() == 0


def test_account_delete_removes_all_rows(client):
    user = make_user(client)
    accept_terms(client)
    client.post("/api/chat", json={"message": "chest pain and i cannot breathe"})
    user_id = user["id"]
    assert client.delete("/api/auth/account").status_code == 200
    with SessionLocal() as db:
        assert db.query(User).filter(User.id == user_id).count() == 0
        assert db.query(Conversation).filter(Conversation.user_id == user_id).count() == 0
        assert db.query(Message).join(Conversation).filter(Conversation.user_id == user_id).count() == 0
