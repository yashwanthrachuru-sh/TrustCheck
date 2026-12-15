# TrustCheck architecture (as built, version 1.0)

This describes what the code does today. Where an early plan changed, the change
and its reason are written down.

## 1. The one rule that shapes everything

```
safety check   ->  runs first, always shown first, cannot be changed
      |
      v
trust profile  ->  explanation style only
```

The safety function is called inside the response engine, so there is no code
path that produces a reply without it. For an urgent result the engine returns
early, with no general causes list and no style paragraph.

## 2. Request flow for one message

```
Browser (React)
   |  1. message + optional numbers + consent flags
   v
POST /api/chat  (backend/routers/chat.py)
   |
   +--> 2. consent check (backend/services.py)         403 when terms not accepted
   |
   +--> 3. save the user message                        only when allow_history
   |
   +--> 4. profiler.analyse_conversation()              only when allow_profile_analysis
   |        signals -> scores -> profile + reasons
   |
   +--> 5. ml_model.predict()                           optional second opinion
   |
   +--> 6. response_engine.generate_reply()
   |        safety.check_symptoms()  -> fixed message first
   |        health_knowledge.find_topic() -> fixed general facts
   |        style paragraph by profile (urgent: skipped)
   |
   +--> 7. save reply, profile snapshot, safety event    only when allow_history
   v
JSON: reply, safety, profile, ml, style_name, flags
```

Key detail: **safety does not depend on consent.** Consent covers
personalisation and storage. Safety protects the user, so it always runs. With
profile analysis off, the reply still starts with the safety text and still
escalates when it must.

## 3. Modules as built

| Path | Purpose | Status |
|------|---------|--------|
| `ai_engine/safety/safety_rules.py` | Three severities, fixed messages, concept patterns, clause-level negation and doubt checks, danger pairs | built |
| `ai_engine/nlp/signals.py` | Seven signal families with matched words | built |
| `ai_engine/trust_profiling/profiler.py` | Scoring rules, abstain state, rule confidence, changing-pattern flag, reasons | built |
| `ai_engine/trust_profiling/ml_model.py` | TF-IDF + logistic regression, holdout report | built |
| `ai_engine/response_engine/health_knowledge.py` | Fixed general text for 11 topics | built |
| `ai_engine/response_engine/response_engine.py` | Safety first, then facts, then style | built |
| `ai_engine/response_engine/static_baseline.py` | One-style baseline for comparison | built |
| `ai_engine/response_engine/llm_client.py` | Optional Ollama or OpenAI-compatible provider, timeout, cache, rejects unsafe text, template fallback | built (off by default) |
| `ai_engine/scenarios/` | Schema, builder, validator | built |
| `ai_engine/evaluation/evaluate.py` | Static vs adaptive report on the development set | built |
| `ai_engine/evaluation/evaluate_heldout.py` | Report on the validation safety set | built |
| `ai_engine/evaluation/evaluate_final_holdout.py` | Report on the final held-out set | built |
| `ai_engine/evaluation/evaluate_system.py` | Adaptive vs static system metrics | built |
| `backend/` | FastAPI, SQLite/optional PostgreSQL, auth, consent, insights, security headers, Origin check, rate limiting, body limit | built |
| `frontend/` | React pages (landing, auth, chat, history, profile, dashboard, evaluation, privacy, about), shared Layout, ProfilePanel, Icons and one design system in `styles.css` | built |
| `tests/` | 187 pytest tests plus the plain-assert safety script | built |

### 3a. How the safety matcher works

No machine learning is involved. The steps are:

1. **Normalise.** Lower-case, unify curly quotes, collapse spaces.
2. **Match concepts.** Each warning sign is a small group of regular
expression patterns, not one exact phrase. So "pain in the middle of my chest"
and "my chest feels tight" reach the same concept.
3. **Read the clause.** For each match, find the clause it sits in (breaks at
`. ; : ! ? ,` and words like *but*, *and*, *however*). Look at the 8 words
before the match for a negation cue: *no*, *not*, *never*, *without*, *denies*.
4. **Doubt wins over a cue.** If the clause has a doubt cue (*not sure*,
*might*, *maybe*, *I think*), the match counts as present. "Not sure whether
this is chest pain" is doubt, not a denial.
5. **Structural rules.** A chest or heart word plus a sensation word close by
(e.g. "heavy feeling in my chest") is urgent even when no phrase list entry
matches. Arm or jaw pain plus sweating or feeling sick is urgent too.
6. **Order of answers.** Live urgent sign -> urgent. Chest sign plus
a companion sign -> urgent. Fever plus stiff neck -> urgent. A denied urgent
sign -> "see a doctor soon" plus a clarification. A "soon" sign -> "soon".
Vague body words with no body part -> "soon" plus a question. Nothing found ->
routine.

A denial is never proof of safety, and a vague message is never answered as
"routine". Both cost a little over-triage. That trade-off is measured in
`data/evaluation/heldout_results.json`.

## 4. Data model (as built)

```text
users(id, email, display_name, password_hash, created_at)
consents(id, user_id, accept_terms, allow_history,
         allow_profile_analysis, allow_research_use, updated_at)
conversations(id, user_id, title, created_at, updated_at)
messages(id, conversation_id, role, content, created_at,
         safety_severity, profile, style_name,
         is_safety_override, signals_json)
profile_snapshots(id, conversation_id, profile, evidence,
                  over_score, under_score, created_at)
safety_events(id, conversation_id, severity, matched_json, created_at)
```

All child rows use `ON DELETE CASCADE`, so deleting a user deletes everything.
SQLite runs with `PRAGMA foreign_keys=ON`. Composite indexes cover
`conversations(user_id, updated_at)`, `messages(conversation_id, id)`,
`profile_snapshots(conversation_id, created_at)` and
`safety_events(conversation_id, created_at)`. `init_db()` adds missing indexes
with `checkfirst=True` without deleting rows. `data/trustcheck.db` is
git-ignored. Set `TRUSTCHECK_DATABASE_URL` to use PostgreSQL; the driver
`psycopg[binary]` is optional.

**Change from the plan:** the plan had a per-data-type consent table. A single
row with four boolean columns is simpler and expresses the same thing. It is
still granular and revocable.

## 5. The profiler, as built (rules, not a model)

Signals come from text: `uncertainty`, `catastrophic_wording`,
`evidence_request`, `skepticism`, `reassurance_seeking`, `minimising`,
`authority_deference`. Numbers come from the optional context panel:
`confidence_1_10`, `sources_checked`, `asks_for_source`, `reassurance_asks`.

Each pattern gets an integer score, for example:

| Signal | Points |
|--------|--------|
| confidence ≥ 8 | +2 to over-trusting |
| sources ≤ 1 | +2 to over-trusting |
| minimising phrase | +2 to over-trusting |
| confidence ≤ 4 | +2 to under-trusting |
| sources ≥ 3 | +2 to under-trusting |
| skepticism phrase | +3 to under-trusting |

Decision:

- `over_trusting` when over ≥ 5 and (over − under) ≥ 3.
- `under_trusting` when under ≥ 5 and (under − over) ≥ 3.
- `uncertain` when the text is under 6 words, when both scores are strong, or
  when no clear stance appears.
- `balanced` otherwise.

Every result carries `reasons`, `method` and `disclaimer`, and the UI shows all
three. Unknown numbers are not guessed: a missing value simply adds no points.

## 5a. Frontend structure (as built)

The React app is served by FastAPI from `frontend/dist` (built with Vite).
All pages share `components/Layout.jsx` (top bar, mobile menu, footer) and the
tokens/component styles in `styles.css`. `components/Icons.jsx` holds inline
SVG icons, so no icon library is needed.

| Page | Path | Data source |
|------|------|-------------|
| Landing | `/` | static content and links |
| Auth | `/signin`, `/register` | `POST /api/auth/register`, `POST /api/auth/login` |
| Chat | `/chat`, `/chat/:id` | `GET/POST /api/chat`, `GET /api/conversations`, `GET /api/consent` |
| History | `/history` | `GET /api/conversations`, `DELETE /api/conversations/:id` |
| Trust profile | `/profile` | `GET /api/insights`, `GET /api/conversations`, latest detail, `GET /api/consent` |
| Dashboard | `/dashboard` | `GET /api/insights`, `GET /api/conversations` |
| Evaluation | `/evaluation` | `GET /api/evaluation` (safety, model, heldout) |
| Privacy | `/privacy` | `GET/PUT /api/consent`, `GET/DELETE /api/conversations`, `DELETE /api/auth/account` |
| About | `/about` | static content |

Safety presentation: the chat page shows a prominent safety banner above the
message list (`role="alert"` for urgent) and a distinct safety line at the top
of each reply. A user can tell a safety instruction from ordinary information at
a glance. See `docs/ui.md`.

## 5b. Security middleware (as built)

`backend/main.py` wraps API requests with:

1. Body-size limit (`MAX_REQUEST_BYTES = 1_000_000`) -> `413`.
2. Origin check on state-changing `/api/*` requests; same-origin or configured
   dev origins only -> `403`.
3. In-process sliding-window rate limits (`backend/rate_limit.py`) for login,
   register and chat -> `429` with `Retry-After`.
4. Security headers on every response (CSP, nosniff, frame deny, referrer
   policy, permissions policy).
5. Generic `500` handler that logs details server-side only.

Optional LLM configuration lives on the server (`TRUSTCHECK_LLM_*`). No key is
sent to the browser. See `docs/deployment.md` for HTTPS, proxy and shared-rate
limiter notes.

## 6. Stack decisions

- **React + Vite** for the UI, plain CSS, no UI framework: fewer moving parts.
- **FastAPI + SQLAlchemy + SQLite**: no server to install for a demo.
- **scikit-learn TF-IDF + logistic regression**: small, fast, explainable
  through feature weights.
- **No LLM by default.** The template reply is always available. Ollama can be
  enabled with environment variables; its text is rejected if it diagnoses,
  promises safety, or names a medicine.
- **Charts as CSS bars**, so the app needs no plotting library at runtime.

## 7. Honest limits (also in the README and the report)

1. The scenario set is synthetic and written by us. It is development and
   regression data, not an independent test set.
2. The safety rules were extended after the first evaluation missed 3 of 23
   urgent cases. The 100% is therefore on tuned data.
3. Negation is handled per clause, but a very long sentence can still put a
   negation in the wrong place. A denied warning sign returns "see a doctor
   soon" with a clarification, so denials never give a silent all-clear.
4. The validation safety set found 8 wording gaps on its first run. Those gaps
   were fixed, so the second run (93.3% urgent recall) is validation data, not
   fully unseen. The first run scored 46.7%. A fresh 22-case final held-out set
   scored 22/22 acceptable, but it is small and author-written.
5. The profiler labels were written by the same author as the rules, so
   agreement is high by construction.
6. The model's holdout split shares sentence templates with training, so 96.7%
   is optimistic.
7. No user study was run. Nothing here measures trust, anxiety, or clinical
   usefulness.
