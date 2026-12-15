"""Sign-up, sign-in, sign-out, profile of the current user, and account deletion."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.config import COOKIE_SECURE, SESSION_DAYS
from backend.database import get_db
from backend.deps import COOKIE_NAME, get_current_user
from backend.models import Consent, User
from backend.schemas import LoginRequest, MessageResponse, RegisterRequest, UserOut
from backend.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str) -> None:
    """Store the token in an HttpOnly cookie.

    HttpOnly: JavaScript cannot read it, so a script injection cannot steal it.
    SameSite=lax: the cookie is not sent by other sites.
    secure: set to True behind HTTPS (we leave it False for local HTTP).
    """
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/",
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=payload.email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # New users start with terms and safety notice NOT accepted. They must
    # accept on the consent screen before the chat works.
    db.add(Consent(user_id=user.id, accept_terms=False))
    db.commit()

    _set_session_cookie(response, create_token(user.id))
    return user


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    # One message for both cases: it does not reveal which emails exist.
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is not correct.")

    _set_session_cookie(response, create_token(user.id))
    return user


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"detail": "Signed out."}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.delete("/account", response_model=MessageResponse)
def delete_account(
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete the account and all related rows (conversations, messages, consents)."""
    db.delete(user)
    db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"detail": "Your account and all saved data were deleted."}
