"""
Database tables.

Design choices, and why:

- `User`: one row per account. We store an email and a password HASH, never
  the password itself.
- `Consent`: one row per user. Every analysis feature checks it. Consent is
  granular: history storage and profile analysis are separate switches.
- `Conversation` and `Message`: the chat. Messages store the assistant reply
  and the result that produced it (safety severity, profile, signals).
- `ProfileSnapshot`: the profile history for the dashboard. It is a small log,
  not a personality record.
- `SafetyEvent`: one row each time safety fired. The dashboard counts these.

Deleting a user deletes all their rows (cascade), which is the data deletion
control required by the project.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def utc_now() -> datetime:
    """Time-zone-aware UTC time. Storing UTC avoids time-zone bugs."""
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    consent = relationship("Consent", back_populates="user", uselist=False, cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    # Always required to use the chat.
    accept_terms: Mapped[bool] = mapped_column(Boolean, default=False)
    # May we save the conversation so the user can read it again?
    allow_history: Mapped[bool] = mapped_column(Boolean, default=True)
    # May we analyse interaction signals and estimate a profile?
    allow_profile_analysis: Mapped[bool] = mapped_column(Boolean, default=True)
    # May we use anonymised text to improve the system later? Off by default.
    allow_research_use: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="consent")


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_user_updated", "user_id", "updated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="conversations")
    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.id"
    )
    profiles = relationship("ProfileSnapshot", back_populates="conversation", cascade="all, delete-orphan")
    safety_events = relationship("SafetyEvent", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_conversation_id_id", "conversation_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(16))  # "user" or "assistant"
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    # Result fields, filled for assistant messages.
    safety_severity: Mapped[str | None] = mapped_column(String(24), nullable=True)
    profile: Mapped[str | None] = mapped_column(String(24), nullable=True)
    style_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_safety_override: Mapped[bool] = mapped_column(Boolean, default=False)
    signals_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    conversation = relationship("Conversation", back_populates="messages")


class ProfileSnapshot(Base):
    __tablename__ = "profile_snapshots"
    __table_args__ = (
        Index("ix_profile_snapshots_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    profile: Mapped[str] = mapped_column(String(24))
    evidence: Mapped[str] = mapped_column(String(16))
    over_score: Mapped[float] = mapped_column(Float, default=0)
    under_score: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    conversation = relationship("Conversation", back_populates="profiles")


class SafetyEvent(Base):
    __tablename__ = "safety_events"
    __table_args__ = (
        Index("ix_safety_events_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    severity: Mapped[str] = mapped_column(String(24))
    matched_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    conversation = relationship("Conversation", back_populates="safety_events")
