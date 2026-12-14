"""
Database setup (SQLAlchemy + SQLite).

Two objects matter here:
- `engine`: the connection to the database file.
- `SessionLocal`: a factory that makes one short-lived database session per
  request. Each request opens a session, uses it, and closes it. That keeps
  requests independent.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.config import DB_PATH

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# `check_same_thread=False` is required because FastAPI may serve a request in
# a different thread. Each request still gets its own session.
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Base class for all database tables."""


def get_db():
    """FastAPI dependency: give one session per request, always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create the tables if they do not exist yet."""
    from backend import models  # noqa: F401  (import registers the tables)

    Base.metadata.create_all(bind=engine)
