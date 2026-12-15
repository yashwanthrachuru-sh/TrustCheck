# TrustCheck API reference

Base URL: `http://localhost:8000`. Interactive documentation: `/docs`.
All endpoints return JSON. Errors use `{"detail": "..."}` with a normal HTTP
status code (400, 401, 403, 404, 409, 422).

## Authentication

The session is a signed token in an **HttpOnly cookie** named `tc_session`,
set by register or login. Scripts and tests may send
`Authorization: Bearer <token>` instead. A token is valid for 7 days
(`TRUSTCHECK_SESSION_DAYS`).

Passwords are stored as `pbkdf2_sha256$<iterations>$<salt>$<hash>`. The server
never stores or returns the password.

---

## Auth

### `POST /api/auth/register`

```json
{"email": "user@example.com", "display_name": "Asha", "password": "at-least-8-chars"}
```

`201` → `{id, email, display_name, created_at}` and sets the session cookie.
`409` when the email is already used. `422` when a field is invalid.

### `POST /api/auth/login`

```json
{"email": "user@example.com", "password": "at-least-8-chars"}
```

`200` → user object, cookie set. `401` for either a wrong email or a wrong
password (one message, so the API does not reveal which emails exist).

### `POST /api/auth/logout`
Clears the cookie. `200` → `{detail}`.

### `GET /api/auth/me`
`200` → user object. `401` when not signed in.

### `DELETE /api/auth/account`
Deletes the user and every related row (consent, conversations, messages,
profile snapshots, safety events), then clears the cookie.

---

## Consent

### `GET /api/consent`
```json
{"accept_terms": true, "allow_history": true, "allow_profile_analysis": true,
 "allow_research_use": false, "updated_at": "..."}
```

### `PUT /api/consent`
Send the same four booleans. `accept_terms` must be `true` before the chat
works. Profile analysis and history storage are separate, revocable switches.

---

## Chat

### `POST /api/chat`

```json
{
  "message": "i have a mild headache for two days. what could it be?",
  "conversation_id": 4,
  "numbers": {"confidence_1_10": 5, "sources_checked": 2, "asks_for_source": "yes"}
}
```

`conversation_id` and `numbers` are optional. `numbers` fields are `null` when
not given.

Response:

```json
{
  "conversation_id": 4,
  "reply": "SAFETY NOTE: ... \n\nGeneral information about headache: ...",
  "safety": {"severity": "routine", "matched": [], "message": "...", "is_emergency": false},
  "profile": {
    "profile": "balanced", "evidence": "moderate",
    "confidence": 0.71, "trajectory": "stable",
    "scores": {"over_trusting": 0, "under_trusting": 0},
    "signals": [{"name": "skepticism", "count": 1, "description": "...", "matched": ["do not trust"]}],
    "reasons": ["..."], "method": "...", "disclaimer": "..."
  },
  "ml": {"profile": "balanced", "confidence": 0.57, "probabilities": {...}, "method": "...", "note": "..."},
  "style_name": "Informative and evidence-aware",
  "topic": "headache",
  "safety_applied": false,
  "style_suppressed": false,
  "profile_consent": true,
  "history_saved": true,
  "sources": ["..."],
  "sections": {
    "safety": "SAFETY NOTE: ...",
    "facts": "General information about ...",
    "style": "How to use this: ...",
    "next_step": "",
    "note": ""
  }
}
```

Rules that the API guarantees:

1. `safety` is always present. `reply` always starts with the fixed safety text
   for that severity.
2. `style_suppressed` is `true` for urgent results. No general list of causes is
   added in that case.
3. With `allow_profile_analysis` off: `ml` is `null`, `profile.profile` is
   `"uncertain"`, and `profile.method` says analysis is disabled. Safety still
   runs.
4. With `allow_history` off: `history_saved` is `false` and
   `conversation_id` is `null`. Nothing is written to the database.
5. `403` when the terms are not accepted. `404` for another user's
   conversation. `422` for an empty or over-long message.

---

## Conversations

| Method | Path | Result |
|--------|------|--------|
| `GET` | `/api/conversations` | List of `{id, title, created_at, updated_at, message_count}`. Optional `?limit=` (1-200, default 100) and `?offset=` (default 0) |
| `GET` | `/api/conversations/{id}` | `{id, title, ..., messages: [...], profiles: [...]}` |
| `DELETE` | `/api/conversations/{id}` | Deletes one conversation |
| `DELETE` | `/api/conversations` | Deletes all of the user's conversations |

Messages include `role`, `content`, `safety_severity`, `profile`,
`style_name`, `is_safety_override` and `signals`. A conversation belongs to one
user only; another user gets `404`.

---

## Insights and evaluation

### `GET /api/insights`
```json
{"conversations": 3, "messages": 6, "safety_events": 1,
 "safety_by_severity": {"urgent": 1},
 "profile_counts": {"balanced": 2, "under_trusting": 1},
 "top_signals": [{"name": "skepticism", "count": 1}],
 "recent_profiles": [...]}
```
Only the signed-in user's data is counted.

### `GET /api/evaluation`
Returns `safety` (from `data/evaluation/evaluation_results.json`), `model`
(from `data/evaluation/ml_report.json`), `heldout` (from
`data/evaluation/heldout_results.json`, the validation set), `final_holdout`
(from `data/evaluation/final_holdout_results.json`) and `system` (from
`data/evaluation/system_evaluation.json`), plus a `missing` list and a note
about what the numbers do and do not show. It computes nothing itself.

## Security and limits

- Responses include `Content-Security-Policy`, `X-Content-Type-Options: nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and a
  `Permissions-Policy` header.
- State-changing `/api/*` requests with a foreign `Origin` header are rejected
  with `403`.
- Request bodies above 1,000,000 bytes are rejected with `413`.
- Login/register and chat are rate-limited per client address (defaults: 60 and
  180 requests per 60 seconds). Over the limit returns `429` with `Retry-After`.
- Unhandled server errors return a generic `500` JSON message; details stay in
  server logs.
- Set `TRUSTCHECK_COOKIE_SECURE=1` behind HTTPS to add the `Secure` cookie flag.

### `GET /api/health`
```json
{"status": "ok", "service": "TrustCheck API", "safety_layer": "active",
 "safety_severities": ["urgent", "see_doctor_soon", "routine"]}
```

---

## Example with curl

```bash
curl -c cookies.txt -X POST http://localhost:8000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@example.com","display_name":"Demo","password":"demo-password-1"}'

curl -b cookies.txt -X PUT http://localhost:8000/api/consent \
  -H 'Content-Type: application/json' \
  -d '{"accept_terms":true,"allow_history":true,"allow_profile_analysis":true,"allow_research_use":false}'

curl -b cookies.txt -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"chest pain and i cannot breathe"}'
```
