"""Read and update the user's privacy and analysis consent."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import get_current_user
from backend.models import User
from backend.schemas import ConsentIn, ConsentOut
from backend.services import get_or_create_consent

router = APIRouter(prefix="/api/consent", tags=["consent"])


@router.get("", response_model=ConsentOut)
def read_consent(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_or_create_consent(db, user.id)


@router.put("", response_model=ConsentOut)
def update_consent(payload: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    consent = get_or_create_consent(db, user.id)
    consent.accept_terms = payload.accept_terms
    consent.allow_history = payload.allow_history
    consent.allow_profile_analysis = payload.allow_profile_analysis
    consent.allow_research_use = payload.allow_research_use
    db.commit()
    db.refresh(consent)
    return consent
