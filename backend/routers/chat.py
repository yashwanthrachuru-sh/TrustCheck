"""The chat endpoint. Safety runs inside the service, before any styling."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.deps import get_current_user
from backend.models import User
from backend.schemas import ChatRequest, ChatResponse
from backend.services import handle_message

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    numbers = payload.numbers.model_dump() if payload.numbers else {}
    try:
        return handle_message(db, user, payload.message.strip(), payload.conversation_id, numbers)
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
