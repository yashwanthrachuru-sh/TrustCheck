# Week 2, Day 5 — Backend, database and the React web app

Date: 14 December 2026

## What we built

| Part | Files |
|------|-------|
| API | `backend/main.py`, `backend/routers/*.py` |
| Database | `backend/database.py`, `backend/models.py` |
| Security | `backend/security.py`, `backend/deps.py` |
| Orchestration | `backend/services.py` |
| Web app | `frontend/src/` (9 pages, 3 components) |
| Tests | `tests/test_api.py`, `tests/test_profiler.py` |

## 1. How one request moves through the system

```
POST /api/chat
  routers/chat.py        validates the JSON
  deps.get_current_user  reads the session cookie, finds the user
  services.handle_message
      consent check
      save user message        (only with history consent)
      profiler                 (only with profile consent)
      ml_model.predict
      response_engine          safety first
      save reply, snapshot, safety event
  JSON response
```

`services.py` is the only place that calls all the engines. That keeps the rules
in one readable function instead of spread across routes.

## 2. Security choices, and the reason for each

| Choice | Why |
|--------|-----|
| PBKDF2-SHA256, 260,000 iterations, random salt | Passwords cannot be recovered from a stolen database file |
| `hmac.compare_digest` | Comparison time does not leak the hash |
| Signed token in an HttpOnly cookie | A script cannot read the session; no token in JavaScript |
| One error message for wrong email and wrong password | The API does not reveal which emails exist |
| Pydantic limits (message ≤ 2000 chars, password ≥ 8) | Bad input is rejected before our code runs |
| `TRUSTCHECK_SECRET_KEY` from the environment | No secret in git; the app warns when it uses the dev key |

## 3. Consent, in code

```python
save_history   = bool(consent.allow_history)
analyse_profile = bool(consent.allow_profile_analysis)
```

- Profile analysis off → no signals, no snapshot, `ml` is `null`, and the profile
  panel says analysis is disabled by consent.
- History off → no conversation row, no messages, `conversation_id` is `null`.
- Safety always runs. Consent never switches it off, because it protects the
  user. Two API tests assert this.

## 4. The pages

| Page | What a user can do |
|------|-------------------|
| `/` | Understand the idea and the safety rule |
| `/signin`, `/register` | Create an account and sign in |
| `/chat` | Talk, see the safety alert, see the profile and its signals |
| `/history` | Open or delete a conversation |
| `/dashboard` | See own counts and profile history |
| `/evaluation` | See the measured results and their limits |
| `/privacy` | Change consent, delete conversations, delete the account |
| `/about` | Read the safety design and the limits |

## 5. How we checked it actually works

We did not stop at "the page renders". We drove the real UI in a headless
browser and read the result:

- Sign-in form → lands on `/chat`, the nav shows "Sign out".
- Composer → the reply appears, the URL becomes `/chat/5`, the profile panel
  fills with signals and the model comparison.
- History → 5 rows; opening one shows its messages and its saved estimate.
- Privacy → "Save settings" shows "Your settings were saved."
- 46 pytest tests pass, including urgent override, consent off, other users'
  data, and account deletion.

## 6. Bug found during that check

After sending the first message, the page navigated to `/chat/<id>`, and the load
effect ran again and replaced the live reasons with the saved summary. Fix: a
`skipReloadFor` ref records the conversation we created ourselves, so the effect
does not reload it. Found by reading the screen, not by the tests — a good
example of why visual checks matter.

## 7. Your exercises

1. Run the app, register a user, and turn profile analysis off. Send an urgent
   message. Explain why the safety alert still appears.
2. Open `backend/services.py` and find the line that decides whether a message is
   saved. Change the consent switch and confirm the change in the API response.
3. In `/docs` (the API page), call `GET /api/insights` and explain each number in
   your own words.
4. Delete your account, then try `GET /api/auth/me`. Explain the 401 you get.
