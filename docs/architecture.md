# TrustCheck architecture (draft, version 0.1)

This is the plan I propose. Nothing here is built yet except the Day 1 programs
and the safety module. Approve or change it before we go further.

## 1. The one rule that shapes everything

```
safety check  ->  (always runs first, always shown, cannot be changed)
      |
      v
trust profile ->  explanation style only
```

If the safety layer finds a concerning case, the safety text is added and the
adaptive layer may only add calm detail. It may never remove, soften or
contradict the safety text. This is per R6 in `requirements-extracted.md`.

## 2. Request flow

```
Browser (React)
   |  1. user message + consent flags
   v
FastAPI  /api/chat
   |
   +--> 2. safety.check_symptoms(text)      -> severity + fixed safety text
   |
   +--> 3. nlp.analyse_turn(text, history)  -> features
   |        sentiment, worry score, repetition, uncertainty, length
   |
   +--> 4. trust_profiling.update(features) -> profile + reasons
   |
   +--> 5. response_engine.generate(text, profile, severity)
   |        LLM (Ollama or API) or template fallback
   |
   +--> 6. compose final reply: safety block + adaptive body
   |
   +--> 7. save turn (if consent), return JSON
   v
Browser shows: answer, profile card with reasons, safety alert, limits
```

## 3. Modules

| Folder | Purpose | Week |
|--------|---------|------|
| `ai_engine/safety/` | Rule-based safety triage. Runs first. Fixed messages | 1-2 |
| `ai_engine/nlp/` | Text cleaning, tokenising, sentiment, worry, repetition, uncertainty | 3 |
| `ai_engine/trust_profiling/` | Rule-based profile with per-signal reasons, updated per turn | 3 |
| `ai_engine/response_engine/` | Provider interface: LLM adapter + template fallback | 4 |
| `ai_engine/evaluation/` | Static vs adaptive comparison, metrics, charts | 7 |
| `backend/` | FastAPI routes, auth, sessions, SQLite, analytics queries | 5 |
| `frontend/` | React app: landing, consent, chat, profile card, dashboards | 6 |
| `data/scenarios/` | Safety test scenarios, benign to concerning | 2 |
| `data/synthetic/` | Generated interaction data for experiments | 2 |
| `tests/` | Unit tests per module | all |
| `src/day01_python_basics/` | Your learning programs. Kept, not deleted | 1 |

## 4. Data model (SQLite, draft)

```text
users(id, email, password_hash, created_at)
consent(user_id, data_type, granted, updated_at)   -- per data type, revocable
sessions(id, user_id, started_at, ended_at)
turns(id, session_id, role, text, features_json, created_at)   -- only with consent
profiles(id, session_id, turn_id, label, score, reasons_json)
safety_events(id, session_id, severity, matched_terms, created_at)
evaluations(id, session_id, condition, instrument, score_before, score_after)
```

Data minimisation: no medical records, no real names required, delete data on
request (a delete endpoint and a delete button).

## 5. Trust profile v0 (rules, not ML)

Features per conversation:

| Feature | How we measure it (simple first version) |
|---------|------------------------------------------|
| worry | Count of worry or catastrophe words, normalised by length |
| repetition | Cosine similarity of TF-IDF vectors between the current message and earlier user messages |
| uncertainty | Count of hedge words ("maybe", "not sure", "could it be") |
| escalation | Trend of worry score over turns (rising, flat, falling) |
| checking | Number of sources the user says they will check, or asks for |
| message length | Mean words per message, very short messages suggest snap decisions |

Score from -1 (under-trust) to +1 (over-trust). Label from thresholds.
Each label comes with a reason list, for example:
`["asks the same worry 3 times", "8 catastrophe words", "does not ask for a source"]`.

We will show these reasons in the UI. That is the explainability requirement R8.

## 6. Stack decisions

- Frontend: **React** (your document allows React or HTML/CSS). React is easier
  for a chat UI with state and dashboards.
- Backend: **FastAPI**.
- Database: **SQLite** at first. It needs no server and no install.
- NLP: pure Python + scikit-learn TF-IDF (Week 3). No heavy models at first.
- LLM: provider interface. Default is the **template fallback** so the app runs
  with no API key. Ollama support is optional and off by default.
- Charts: Matplotlib images for the report, plus a simple chart on the dashboard.

## 7. Honest limits to write in the report

- Safety rules use keyword matching. They can miss (false negative) and can
  over-trigger (false positive). We will measure both on our scenario set.
- Negation ("no chest pain") is not handled in version 0.
- The profile is heuristic. No labelled dataset means no ML claim.
- Typing speed and age are weak, noisy signals. We keep them optional.
