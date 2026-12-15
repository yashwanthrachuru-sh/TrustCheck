# Testing report

Date: 15 December 2026

## 1. Automated test suite

Command:

```bash
.venv/bin/python -m pytest -q
```

Result: **187 passed**, 1 deprecation warning (`httpx` with Starlette
`TestClient`; the test client still works).

| Test file | Area | Count |
|-----------|------|-------|
| `tests/test_api.py` | Auth, consent, chat, insights, history, accounts | 17 |
| `tests/test_safety_rules.py` | Plain-assert safety script (not pytest) | — |
| `tests/test_safety_nlp.py` | Negation, doubt, paraphrase, vague wording | 39 |
| `tests/test_safety_adversarial.py` | Typos, informal, contradictions, long text, context, override attempts | 30 |
| `tests/test_heldout.py` | Validation safety set schema, leakage, recall floor, report | 12 |
| `tests/test_scenarios.py` | Dataset schema and validator error checks | 20 |
| `tests/test_profiler.py` | Signals, profiler, response styles, static baseline | 15 |
| `tests/test_trust_profile_advanced.py` | Overlap counting, contradictions, changing patterns, confidence, wording | 8 |
| `tests/test_response_engine.py` | Adaptive styles, structured sections, LLM safety filter/providers/fallback/cache | 22 |
| `tests/test_security.py` | Headers, Origin check, body limit, rate limit, hashes, tokens, cookies, ownership | 14 |
| `tests/test_database.py` | Indexes, foreign keys, pagination, cascade deletion, idempotent init | 6 |
| `tests/test_evaluation_system.py` | Final held-out schema/no leakage, system metrics | 4 |
| **Total** | Collected pytest cases | **187** |

(Counts include parametrised cases from `pytest --collect-only`.)

Additional checks:

```bash
.venv/bin/python -m ai_engine.scenarios.validate_scenarios
# Checked 121 scenarios in scenarios_v1.csv
# Errors: 0   Warnings: 1 (uncertain has only 4 rows, intentional)

.venv/bin/python tests/test_safety_rules.py
# All tests passed (plain-assert script)

.venv/bin/python -m ai_engine.evaluation.evaluate
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout
.venv/bin/python -m ai_engine.evaluation.evaluate_final_holdout
.venv/bin/python -m ai_engine.evaluation.evaluate_system
.venv/bin/python -m ai_engine.trust_profiling.ml_model
```

## 2. Frontend build

```bash
cd frontend && npm run build
```

Result: success. Vite built `frontend/dist/` (49 modules).

## 3. Browser and end-to-end verification

Headless Chrome (Playwright) against the running FastAPI server with the
production build:

- Register: empty form shows three client-side validation messages; password
  visibility toggle changes the input type; valid registration lands on
  `/privacy` with a success message.
- Sign out, then sign in with a wrong password: error message shown. Sign in
  with the right password: redirect to `/chat`.
- Consent: accept terms, save settings, success message shown.
- Chat: routine message returns a reply that starts with the fixed safety note
  and tag "General information". Urgent message ("chest pain and I cannot
  breathe") shows the red urgent banner and urgent reply; style is paused.
- New conversation resets to the empty state.
- Dashboard, trust profile, history, evaluation and about pages render real
  backend data. Evaluation shows 38/38 validation and 22/22 final held-out.
- Mobile viewport 390x844: landing and chat have no horizontal overflow; mobile
  menu opens; empty-chat heading and suggestions are visible.
- No JavaScript page errors. Console 401 messages came from expected
  unauthenticated `/api/auth/me` checks and the deliberate wrong-password test.

Screenshots: `docs/screenshots/` (desktop and mobile).

The same journey is repeatable from the repository:

```bash
.venv/bin/python scripts/ui_smoke_test.py
```

It expects the server on `http://127.0.0.1:8000`, uses headless Chrome, and
prints a JSON summary. It registers a temporary test user, checks validation,
login, consent, routine and urgent chat, pages, mobile layout, conversation
delete and account delete.

## 4. Security test coverage

- Security headers and CSP on API responses.
- Cross-site state-changing request rejected (Origin check), same-origin
  allowed.
- Oversized request body rejected with 413.
- Auth rate limit returns 429 with `Retry-After`.
- PBKDF2 password hash is salted, not reversible, and verifies.
- Session token tamper and expiry rejected.
- Cookie has HttpOnly and SameSite=Lax; Secure flag can be enabled by config.
- Protected endpoints return 401 when signed out.
- Another user cannot read or delete a conversation.
- Login error does not reveal whether an email exists.

## 5. Known test limits

- Tests use a temporary SQLite database, not PostgreSQL.
- Rate limiting is in-process; multi-worker behaviour is not tested.
- Headless browser tests use one desktop and one mobile viewport; they do not
  replace usability testing with people.
- All data is synthetic; no clinical validation or user study has been done.
