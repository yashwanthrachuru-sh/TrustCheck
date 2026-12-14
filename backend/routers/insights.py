"""
Insights for the user dashboard.

It reports only the signed-in user's own data. It never mixes users.
"""

import json
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import get_current_user
from backend.models import Conversation, Message, ProfileSnapshot, SafetyEvent, User
from backend.schemas import InsightsOut, ProfileSnapshotOut

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/insights", response_model=InsightsOut)
def insights(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation_ids = [row.id for row in db.query(Conversation).filter(Conversation.user_id == user.id).all()]

    if not conversation_ids:
        return InsightsOut(
            conversations=0,
            messages=0,
            safety_events=0,
            safety_by_severity={},
            profile_counts={},
            top_signals=[],
            recent_profiles=[],
        )

    messages = db.query(Message).filter(Message.conversation_id.in_(conversation_ids)).all()
    events = db.query(SafetyEvent).filter(SafetyEvent.conversation_id.in_(conversation_ids)).all()
    snapshots = (
        db.query(ProfileSnapshot)
        .filter(ProfileSnapshot.conversation_id.in_(conversation_ids))
        .order_by(ProfileSnapshot.id.desc())
        .all()
    )

    # Count the signal names that appeared in assistant messages.
    signal_counter: Counter[str] = Counter()
    for message in messages:
        if message.role != "assistant" or not message.signals_json:
            continue
        try:
            for signal in json.loads(message.signals_json):
                signal_counter[signal["name"]] += 1
        except (ValueError, KeyError, TypeError):
            continue

    return InsightsOut(
        conversations=len(conversation_ids),
        messages=len(messages),
        safety_events=len(events),
        safety_by_severity=dict(Counter(event.severity for event in events)),
        profile_counts=dict(Counter(snapshot.profile for snapshot in snapshots)),
        top_signals=[{"name": name, "count": count} for name, count in signal_counter.most_common(6)],
        recent_profiles=[
            ProfileSnapshotOut.model_validate(snapshot) for snapshot in snapshots[:12]
        ],
    )
