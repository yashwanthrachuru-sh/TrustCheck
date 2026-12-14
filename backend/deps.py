"""
Shared FastAPI dependencies.

`get_current_user` reads the session from:
- the HttpOnly cookie set at login (browser), or
- an `Authorization: Bearer <token>` header (scripts and tests).
"""

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User
from backend.security import read_token

COOKIE_NAME = "tc_session"


def get_current_user(
    db: Session = Depends(get_db),
    tc_session: str | None = Cookie(default=None, alias=COOKIE_NAME),
    authorization: str | None = Header(default=None),
) -> User:
    token = tc_session
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()

    user_id = read_token(token or "")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to continue.")

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found.")
    return user
