"""
Database setup (SQLAlchemy).

SQLite is the default for local development. Set TRUSTCHECK_DATABASE_URL to a
PostgreSQL URL to use PostgreSQL in deployment; install the driver first, for
example `pip install "psycopg[binary]"`. No existing SQLite data is moved or
changed automatically.

Two objects matter here:
- `engine`: the connection to the database file (or server).
- `SessionLocal`: a factory that makes one short-lived database session per
  request. Each request opens a session, uses it, and closes it.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.config import DATABASE_URL, DB_PATH

if DATABASE_URL:
    # Optional PostgreSQL (or other SQLAlchemy) deployment URL.
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
    IS_SQLITE = engine.dialect.name == "sqlite"
else:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{DB_PATH}",
        # `check_same_thread=False` is required because FastAPI may serve a
        # request in a different thread. Each request still gets its own session.
        connect_args={"check_same_thread": False},
        future=True,
    )
    IS_SQLITE = True


if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        """Turn on foreign-key checks for every new SQLite connection."""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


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
    """Create the tables and indexes if they do not exist yet.

    `create_all` does not add new indexes to a table that already exists, so
    the index loop below adds them safely with `checkfirst=True`. It never
    deletes or rewrites existing rows.
    """
    from backend import models  # noqa: F401  (import registers the tables)

    Base.metadata.create_all(bind=engine)
    for table in Base.metadata.sorted_tables:
        for index in table.indexes:
            index.create(bind=engine, checkfirst=True)
