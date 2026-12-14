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
| `ai_engine/safety/safety_rules.py` | Three severities, fixed messages, phrase rules, danger pairs | built |
| `ai_engine/nlp/signals.py` | Seven signal families with matched words | built |
| `ai_engine/trust_profiling/profiler.py` | Scoring rules, abstain state, reasons | built |
| `ai_engine/trust_profiling/ml_model.py` | TF-IDF + logistic regression, holdout report | built |
| `ai_engine/response_engine/health_knowledge.py` | Fixed general text for 11 topics | built |
| `ai_engine/response_engine/response_engine.py` | Safety first, then facts, then style | built |
| `ai_engine/response_engine/static_baseline.py` | One-style baseline for comparison | built |
| `ai_engine/response_engine/llm_client.py` | Optional Ollama, rejects unsafe text | built (off by default) |
| `ai_engine/scenarios/` | Schema, builder, validator | built |
| `ai_engine/evaluation/evaluate.py` | Static vs adaptive report | built |
| `backend/` | FastAPI, SQLite, auth, consent, insights | built |
| `frontend/` | React pages, chat, dashboard, evaluation | built |
| `tests/` | 46 pytest tests plus the plain-assert safety script | built |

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
`data/trustcheck.db` is git-ignored.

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
2. The safety list was extended after the first evaluation missed 3 of 23 urgent
   cases. The 100% is therefore on tuned data.
3. Negation is not handled: "no chest pain" can still raise an urgent warning.
4. The profiler labels were written by the same author as the rules, so
   agreement is high by construction.
5. The model's holdout split shares sentence templates with training, so 96.7%
   is optimistic.
6. No user study was run. Nothing here measures trust, anxiety, or clinical
   usefulness.
