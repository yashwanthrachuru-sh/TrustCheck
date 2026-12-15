"""Conversation history: list, read and delete."""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import get_current_user
from backend.models import Conversation, User
from backend.schemas import (
    ConversationDetail,
    ConversationSummary,
    MessageOut,
    MessageResponse,
    ProfileSnapshotOut,
)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _to_message_out(message) -> MessageOut:
    """Turn a stored message into API JSON, including the saved signals."""
    try:
        raw_signals = json.loads(message.signals_json or "[]")
    except ValueError:
        raw_signals = []
    return MessageOut(
        id=message.id,
        role=message.role,
        content=message.content,
        created_at=message.created_at,
        safety_severity=message.safety_severity,
        profile=message.profile,
        style_name=message.style_name,
        is_safety_override=bool(message.is_safety_override),
        signals=raw_signals if isinstance(raw_signals, list) else [],
    )


@router.get("", response_model=list[ConversationSummary])
def list_conversations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        ConversationSummary(
            id=row.id,
            title=row.title,
            created_at=row.created_at,
            updated_at=row.updated_at,
            message_count=len(row.messages),
        )
        for row in rows
    ]


@router.get("/{conversation_id}", response_model=ConversationDetail)
def read_conversation(
    conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    row = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    return ConversationDetail(
        id=row.id,
        title=row.title,
        created_at=row.created_at,
        updated_at=row.updated_at,
        messages=[_to_message_out(message) for message in sorted(row.messages, key=lambda m: m.id)],
        profiles=[ProfileSnapshotOut.model_validate(snapshot) for snapshot in row.profiles],
    )


@router.delete("/{conversation_id}", response_model=MessageResponse)
def delete_conversation(
    conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    row = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(row)
    db.commit()
    return {"detail": "Conversation deleted."}


@router.delete("", response_model=MessageResponse)
def delete_all_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete every saved message for this user, but keep the account."""
    rows = db.query(Conversation).filter(Conversation.user_id == user.id).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return {"detail": f"Deleted {len(rows)} conversation(s)."}
