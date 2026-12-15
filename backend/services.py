"""
Chat service: the place where all engines meet.

Order of work for one message:

    1. Check consent (the chat needs accepted terms).
    2. Safety check          -> always runs, cannot be switched off.
    3. Trust profile         -> only when the user allowed profile analysis.
    4. Trained model compare -> optional second opinion, clearly labelled.
    5. Build the reply       -> safety first, facts, then style.
    6. Save                 -> only when the user allowed history storage.

Why safety runs even when profile consent is off: consent covers the
personalisation features (profiling, history). Safety is the core product
function and it protects the user, so it always runs. This is written in
README and docs/architecture.md.
"""

import json

from sqlalchemy.orm import Session

from ai_engine.response_engine.response_engine import generate_reply
from ai_engine.safety.safety_rules import SEVERITY_ROUTINE
from ai_engine.trust_profiling import ml_model
from ai_engine.trust_profiling.profiler import analyse_conversation
from backend.models import Consent, Conversation, Message, ProfileSnapshot, SafetyEvent

# The trained model is fitted once, on first use, and kept in memory.
_MODEL = None


def get_model():
    """Train the ML comparison model once and reuse it."""
    global _MODEL
    if _MODEL is None:
        frame = ml_model.load_texts()
        _MODEL = ml_model.train_model(frame)
    return _MODEL


def get_or_create_consent(db: Session, user_id: int) -> Consent:
    consent = db.query(Consent).filter(Consent.user_id == user_id).first()
    if consent is None:
        consent = Consent(user_id=user_id)
        db.add(consent)
        db.commit()
        db.refresh(consent)
    return consent


def get_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation | None:
    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )


def _make_title(text: str) -> str:
    """Use the start of the first message as the conversation title."""
    clean = " ".join(text.split())
    return (clean[:57] + "...") if len(clean) > 60 else clean


def handle_message(db: Session, user, message: str, conversation_id: int | None, numbers: dict | None) -> dict:
    """Run one chat turn and return the response payload as a dict."""
    consent = get_or_create_consent(db, user.id)
    if not consent.accept_terms:
        raise PermissionError("Please accept the terms and safety notice before you start.")

    numbers = {key: value for key, value in (numbers or {}).items() if value is not None}
    save_history = bool(consent.allow_history)
    analyse_profile = bool(consent.allow_profile_analysis)

    # --- conversation and user message -------------------------------------
    conversation: Conversation | None = None
    if save_history:
        if conversation_id is not None:
            conversation = get_conversation(db, user.id, conversation_id)
            if conversation is None:
                raise LookupError("Conversation not found.")
            # Load earlier turns so the profile reads the whole conversation.
            earlier_user_texts = [
                row.content for row in conversation.messages if row.role == "user"
            ]
        else:
            conversation = Conversation(user_id=user.id, title=_make_title(message))
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            earlier_user_texts = []

        db.add(Message(conversation_id=conversation.id, role="user", content=message))
        db.commit()
    else:
        earlier_user_texts = []

    texts = earlier_user_texts + [message]

    # --- engines -----------------------------------------------------------
    # Safety first. It never depends on consent, because it protects the user.
    profile_result = analyse_conversation(texts, numbers) if analyse_profile else None

    ml_result = None
    if analyse_profile:
        try:
            ml_result = ml_model.predict(get_model(), texts)
        except Exception:  # noqa: BLE001 - a model problem must not block the reply
            ml_result = None

    # The reply engine checks safety itself. It is the single source of the
    # safety text, so the API can never send a reply without it.
    result = generate_reply(texts, numbers, profile_result)

    # --- persistence -------------------------------------------------------
    saved = False
    profile_payload = profile_result or {
        "profile": "uncertain",
        "evidence": "low",
        "scores": {"over_trusting": 0, "under_trusting": 0},
        "signals": [],
        "reasons": ["Profile analysis is off: you turned it off in your privacy settings."],
        "method": "Not analysed. Profile analysis is disabled by consent.",
        "disclaimer": "No profile was estimated for this conversation.",
    }

    if save_history and conversation is not None:
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=result["reply"],
            safety_severity=result["safety"]["severity"],
            profile=profile_payload["profile"],
            style_name=result["style_name"],
            is_safety_override=result["style_suppressed"],
            signals_json=json.dumps(profile_payload["signals"]),
        )
        db.add(assistant_message)

        if analyse_profile:
            db.add(
                ProfileSnapshot(
                    conversation_id=conversation.id,
                    profile=profile_payload["profile"],
                    evidence=profile_payload["evidence"],
                    over_score=float(profile_payload["scores"].get("over_trusting", 0)),
                    under_score=float(profile_payload["scores"].get("under_trusting", 0)),
                )
            )

        if result["safety"]["severity"] != SEVERITY_ROUTINE:
            db.add(
                SafetyEvent(
                    conversation_id=conversation.id,
                    severity=result["safety"]["severity"],
                    matched_json=json.dumps(result["safety"]["matched"]),
                )
            )

        db.commit()
        db.refresh(conversation)
        saved = True

    return {
        "conversation_id": conversation.id if conversation is not None else None,
        "reply": result["reply"],
        "safety": result["safety"],
        "profile": profile_payload,
        "ml": ml_result,
        "style_name": result["style_name"],
        "topic": result["topic"],
        "safety_applied": result["safety_applied"],
        "style_suppressed": result["style_suppressed"],
        "profile_consent": analyse_profile,
        "history_saved": saved,
        "sources": result["sources"],
        "sections": result.get("sections", {}),
    }
