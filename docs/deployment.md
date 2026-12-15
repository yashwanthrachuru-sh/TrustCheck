# Deployment guide

TrustCheck is a single FastAPI service. It serves the JSON API and the built
React app from `frontend/dist`. That is the simplest deployment: one service,
one origin, no CORS setup needed.

## 1. Production environment variables

Use `.env.example` as the list. Never commit real secrets.

| Variable | Production guidance |
|----------|---------------------|
| `TRUSTCHECK_SECRET_KEY` | Required. Long random value, for example `python3 -c "import secrets; print(secrets.token_hex(32))"`. |
| `TRUSTCHECK_COOKIE_SECURE` | Set to `1` behind HTTPS. |
| `TRUSTCHECK_DATABASE_URL` | Optional PostgreSQL URL. Leave empty for SQLite. |
| `TRUSTCHECK_DB_PATH` | Path for SQLite when deployed on a server with a persistent disk. |
| `TRUSTCHECK_DEV_ORIGINS` | Only needed if a separate frontend dev server or another allowed origin exists. |
| `TRUSTCHECK_TRUST_PROXY` | Set to `1` only behind a trusted reverse proxy that sets `X-Forwarded-For`. |
| `TRUSTCHECK_RATE_LIMIT_AUTH` / `_CHAT` | Requests per 60 seconds per client address. Defaults: 60 / 180. |
| `TRUSTCHECK_USE_LLM` | Keep `0` unless you have a configured model. |
| `TRUSTCHECK_LLM_*` | Server-side only. Never put `TRUSTCHECK_LLM_API_KEY` in frontend code. |

## 2. Build steps

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
```

## 3. Start the server

Local / simple server:

```bash
.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

With a process manager (multiple workers are fine; rate limits are per
process):

```bash
.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 2
```

A `Procfile` is included:

```text
web: uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Health check path: `GET /api/health`. It returns `{"status":"ok", ...}`.

## 4. Database

### SQLite (default)

- Works for one server with a persistent disk.
- Set `TRUSTCHECK_DB_PATH` to a path on the persistent volume.
- `init_db()` creates tables and indexes safely at startup. It never deletes
  rows.
- `data/trustcheck.db` is git-ignored. Back up the file before upgrades if it
  contains data you need.

### PostgreSQL (optional)

1. Create a database and a user.
2. Install the driver: `.venv/bin/pip install "psycopg[binary]"`.
3. Set:
   `TRUSTCHECK_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`
4. Start the app. `init_db()` creates the tables, indexes and cascade rules.

No automatic migration tool is included; existing SQLite data is not moved to
PostgreSQL automatically.

## 5. HTTPS and reverse proxy

Put the service behind a reverse proxy (for example Caddy or nginx) that
terminates HTTPS and forwards to port 8000. Then set
`TRUSTCHECK_COOKIE_SECURE=1` and `TRUSTCHECK_TRUST_PROXY=1`.

Recommended proxy headers: `Host`, `X-Forwarded-For`, `X-Forwarded-Proto`.

The app sends these security headers on responses:

- `Content-Security-Policy` (self-hosted scripts, styles, fonts allow-list)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`
- `Permissions-Policy` (camera, microphone, geolocation disabled)

## 6. Logging and error monitoring

- The app logs startup warnings and unhandled exceptions to standard output
  with the `trustcheck` logger name.
- Unhandled errors return a generic `500` JSON message; details stay in logs.
- Collect stdout/stderr with your platform's log viewer or a log service.
- Add an error monitoring service (for example Sentry) by wrapping the ASGI app
  or adding a logging handler; no service is required for local use.
- Review logs for repeated `429` responses and for rate-limit pressure.

## 7. Dependency review

Direct dependencies are pinned in `requirements.txt` and `frontend/package.json`.
Before a public deployment:

```bash
.venv/bin/pip list
cd frontend && npm audit
```

The app intentionally uses the Python standard library for password hashing
(PBKDF2), session signing (HMAC) and HTTP requests to the optional LLM.

## 8. Verification after deployment

```bash
curl -s https://YOUR-DOMAIN/api/health
```

Then register a test account, accept the notice, send a mild symptom, and send
"chest pain and I cannot breathe". Confirm the urgent safety alert appears.
Delete the test account from Privacy.

## 9. Security notes and unresolved items

- Rate limiting is in memory and per process. For multiple replicas, use a
  shared limiter (for example Redis).
- CSRF protection uses `SameSite=Lax` cookies plus an Origin check on
  state-changing API requests. Add a per-session CSRF token if you add more
  browser integrations.
- Error responses are generic, but FastAPI validation errors return field
  details by design.
- Set a real secret and HTTPS before any real user data is stored.
- Do not market or present this app as clinically validated or as a medical
  device. It is a final-year academic project using synthetic evaluation data.
