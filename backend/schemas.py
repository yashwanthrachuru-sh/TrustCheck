"""
Request and response models (Pydantic).

FastAPI uses these to:
- validate input before our code runs,
- document the API automatically at /docs,
- shape the JSON we send back.

A wrong type (for example a 5000-character password) is rejected with a clear
422 error, so our handlers can assume clean input.
"""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$"


class RegisterRequest(BaseModel):
    email: str = Field(min_length=6, max_length=255)
    display_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        import re

        value = value.strip().lower()
        if not re.match(EMAIL_PATTERN, value):
            raise ValueError("enter a valid email address")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    display_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ConsentIn(BaseModel):
    accept_terms: bool = True
    allow_history: bool = True
    allow_profile_analysis: bool = True
    allow_research_use: bool = False


class ConsentOut(ConsentIn):
    updated_at: datetime

    model_config = {"from_attributes": True}


class InteractionNumbers(BaseModel):
    """Optional context the user can give in the chat panel.

    These numbers make the profile estimate better, but the chat works
    without them. `None` means "not given".
    """

    confidence_1_10: int | None = Field(default=None, ge=1, le=10)
    sources_checked: int | None = Field(default=None, ge=0, le=10)
    asks_for_source: str | None = Field(default=None, pattern="^(yes|no)$")
    reassurance_asks: int | None = Field(default=None, ge=0, le=10)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: int | None = None
    numbers: InteractionNumbers | None = None


class SafetyOut(BaseModel):
    severity: str
    matched: list[str]
    message: str
    is_emergency: bool


class SignalOut(BaseModel):
    name: str
    count: int
    description: str
    matched: list[str]


class ProfileOut(BaseModel):
    profile: str
    evidence: str
    confidence: float = 0.0
    trajectory: str = "unknown"
    scores: dict[str, int]
    signals: list[SignalOut]
    reasons: list[str]
    method: str
    disclaimer: str


class MlOut(BaseModel):
    profile: str
    confidence: float
    probabilities: dict[str, float]
    method: str
    note: str


class ChatResponse(BaseModel):
    conversation_id: int | None
    reply: str
    safety: SafetyOut
    profile: ProfileOut
    ml: MlOut | None = None
    style_name: str
    topic: str
    safety_applied: bool
    style_suppressed: bool
    profile_consent: bool
    history_saved: bool
    sources: list[str]
    sections: dict[str, str] = {}


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    safety_severity: str | None = None
    profile: str | None = None
    style_name: str | None = None
    is_safety_override: bool = False
    # Parsed from the stored signals_json, so the chat page can rebuild the
    # panel when a user opens an older conversation.
    signals: list[dict] = []

    model_config = {"from_attributes": True}


class ConversationSummary(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int


class ConversationDetail(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut]
    profiles: list["ProfileSnapshotOut"] = []


class ProfileSnapshotOut(BaseModel):
    id: int
    conversation_id: int
    profile: str
    evidence: str
    over_score: float
    under_score: float
    created_at: datetime

    model_config = {"from_attributes": True}


class InsightsOut(BaseModel):
    conversations: int
    messages: int
    safety_events: int
    safety_by_severity: dict[str, int]
    profile_counts: dict[str, int]
    top_signals: list[dict]
    recent_profiles: list[ProfileSnapshotOut]


class MessageResponse(BaseModel):
    detail: str


# ConversationDetail uses ProfileSnapshotOut as a forward reference, because it
# is defined further up the file. This call resolves the reference.
ConversationDetail.model_rebuild()
