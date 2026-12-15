"""
Backend settings.

All settings come from environment variables, with safe local defaults.
No secret is written in this file. For a real deployment, set
TRUSTCHECK_SECRET_KEY to a long random value.

Example (Linux / macOS):
    export TRUSTCHECK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# SQLite file. It is in .gitignore, so user data never enters git.
DB_PATH = Path(os.environ.get("TRUSTCHECK_DB_PATH", PROJECT_ROOT / "data" / "trustcheck.db"))

# Optional full SQLAlchemy URL, for example a PostgreSQL URL in deployment:
#   TRUSTCHECK_DATABASE_URL=postgresql+psycopg://user:pass@host/db
# When it is not set, the local SQLite file above is used.
DATABASE_URL = os.environ.get("TRUSTCHECK_DATABASE_URL", "").strip()

# Secret used to sign session tokens. The default is for local use only.
# The app warns at startup when the default is used.
SECRET_KEY = os.environ.get("TRUSTCHECK_SECRET_KEY", "dev-only-change-me")
USING_DEFAULT_SECRET = "TRUSTCHECK_SECRET_KEY" not in os.environ

# Set to 1 behind HTTPS so the session cookie has the Secure flag.
COOKIE_SECURE = os.environ.get("TRUSTCHECK_COOKIE_SECURE", "0") == "1"

# How long a login lasts.
SESSION_DAYS = int(os.environ.get("TRUSTCHECK_SESSION_DAYS", "7"))

# Browser origin of the Vite dev server. The build served by FastAPI does not
# need this; the dev server does.
DEV_ORIGINS = os.environ.get(
    "TRUSTCHECK_DEV_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

# Input limits. They stop very large requests.
MAX_MESSAGE_CHARS = 2000
MAX_MESSAGES_PER_CONVERSATION = 200
MAX_REQUEST_BYTES = 1_000_000
