# TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated Health Symptom Assistant

A working, non-diagnostic health information assistant. It adapts **how** it
explains, based on the user's interaction pattern, and it never adapts **what**
is safe.

Final-year B.Tech (CSM / AI-ML) major project.

> **Status: version 1.2 (final-year project build).** The safety engine, trust
> profiler, adaptive response engine, optional guarded LLM, trained comparison
> model, FastAPI backend, SQLite/PostgreSQL-ready database layer, redesigned
> React web app, evaluation dashboards and test suite are built and run. Every
> number in this README comes from our own runs on synthetic data, and each one
> says what produced it.

---

## 1. The problem

Commercial symptom checkers answer in the same fixed style for every user.
People react to that answer in very different ways:

- **Over-trusting:** takes the answer as a verdict. Anxiety grows with trust in
  the tool. This is *cyberchondria*: health anxiety that online searching makes
  worse.
- **Balanced:** reads the answer, checks a source or two, then decides.
- **Under-trusting / skeptical:** doubts everything, checks many sites, and may
  ignore a useful warning.

A fixed answer cannot serve both. TrustCheck estimates the pattern, shows the
signals it used, and changes the explanation style.

## 2. What the app does

1. The user describes symptoms in a web chat, with optional context numbers
   (confidence, sources checked, asks for a source).
2. A **deterministic safety engine** checks every message first. It handles
   paraphrases, clause-level negation and doubt, common typos, long messages,
   multiple symptoms and attempts to override safety.
3. With consent, an **explainable rule-based profiler** estimates a tentative
   communication profile, with rule confidence, changing-pattern flag, signals
   and reasons.
4. A **trained model** (TF-IDF + logistic regression) gives a second opinion,
   shown separately and clearly labelled as a synthetic-data model.
5. The **response engine** builds structured reply sections: fixed safety text
   first, then general health information, then a style paragraph for the
   profile. An optional guarded LLM may only reword the style paragraph.
6. A dashboard shows the user's own statistics. Trust profile and evaluation
   pages show real backend data, including development, validation and final
   held-out results with their limits.

## 3. What it is not

- Not a diagnosis system, not a medical device, not a triage tool.
- It does not detect or measure any psychological or medical condition.
  "Interaction profile" is a **behaviour label from a written rule set**.
- It stores no real medical records and needs no real name.
- It is not trained on real patients. Development and testing use synthetic
  scenarios written by us.

## 4. Screens and features

| Page | Path | What it does |
|------|------|--------------|
| Landing | `/` | Hero, feature overview, how it works, profiles, safety and privacy sections |
| Sign in / Sign up | `/signin`, `/register` | Account creation, validation, password visibility, loading and error states |
| Chat | `/chat` | Conversation, history rail, new chat, live safety banner, formatted replies, timestamps, profile panel, optional context, retry |
| History | `/history` | Saved conversations, open and delete |
| Trust profile | `/profile` | Latest interaction profile, contributing signals, uncertainty explanation, profile history |
| Dashboard | `/dashboard` | Welcome, own statistics, recent conversations, profile mix, safety notices, signals |
| Evaluation | `/evaluation` | Held-out and development results, static vs adaptive, safety intervention stats, profiler and model numbers, honest limits |
| Privacy | `/privacy` | Consent switches, what data is collected and why, delete one/all conversations, delete account |
| About & safety | `/about` | Safety design, limits, what the project does not do |

Every page uses the same design system (`frontend/src/styles.css`), loads real
backend data, and has loading, empty, error and success states. Screenshots of
the running app are in `docs/screenshots/`; details are in `docs/ui.md`.

## 5. Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, React Router, Vite, plain CSS |
| API | FastAPI 0.168, Uvicorn, Pydantic |
| Database | SQLite through SQLAlchemy 2 |
| NLP / ML | scikit-learn (TF-IDF, logistic regression), pandas, NumPy |
| Safety | Hand-written rules, no model involved |
| Auth | PBKDF2-SHA256 password hashes, HMAC-signed session cookie (HttpOnly) |
| Security | Security headers, Origin check, in-memory rate limits, body-size limit |
| Database | SQLite default, optional PostgreSQL via `TRUSTCHECK_DATABASE_URL` |
| Tests | pytest (187 tests) |

## 6. Quick start

### Linux / macOS

```bash
cd TrustCheck
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Build the web app once (needs Node 18 or newer)
cd frontend && npm install && npm run build && cd ..

# Review local environment options (no real secrets are included)
cp .env.example .env

# Optional for production: set a real session secret
export TRUSTCHECK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"

.venv/bin/python -m uvicorn backend.main:app --reload --port 8000
```

### Windows (PowerShell)

```powershell
cd TrustCheck
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
cd frontend; npm install; npm run build; cd ..

$env:TRUSTCHECK_SECRET_KEY = "change-this-to-a-long-random-value"
.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```

Open <http://localhost:8000/>. The API documentation is at
<http://localhost:8000/docs>.

### Frontend development mode

```bash
# terminal 1
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000
# terminal 2
cd frontend && npm run dev      # http://localhost:5173, /api is proxied to 8000
```

## 7. Tests and scripts

```bash
.venv/bin/python -m pytest tests/ -q                            # 187 tests
python3 tests/test_safety_rules.py                              # plain-assert safety checks

.venv/bin/python -m ai_engine.scenarios.scenario_builder        # rebuild the dataset
.venv/bin/python -m ai_engine.scenarios.validate_scenarios      # check dataset quality
.venv/bin/python -m ai_engine.evaluation.evaluate               # dev static vs adaptive report
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout       # validation safety set
.venv/bin/python -m ai_engine.evaluation.evaluate_final_holdout # final held-out set
.venv/bin/python -m ai_engine.evaluation.evaluate_system        # system-level checks
.venv/bin/python -m ai_engine.trust_profiling.ml_model          # train and score the model
```

## 8. Results (from our own runs, synthetic data only)

| Measure | Value | Produced by |
|---------|-------|-------------|
| Synthetic scenarios | 121 | `scenario_builder.py` |
| Safety severity agreement | 100% (121/121) | `evaluate.py` |
| Urgent cases detected | 23/23 | `evaluate.py` |
| "Safety must override" cases respected | 69/69 | `evaluate.py` |
| Fixed safety text present word for word | 100% | `evaluate.py` |
| Validation safety set: acceptable range | 38/38 (100%) | `evaluate_heldout.py` |
| Validation safety set: exact severity | 30/38 (79%) | `evaluate_heldout.py` |
| Validation urgent recall | 14/15 (93.3%) | `evaluate_heldout.py` |
| Final held-out set: acceptable range | 22/22 (100%) | `evaluate_final_holdout.py` |
| Final held-out urgent recall | 13/13 (100%) | `evaluate_final_holdout.py` |
| Response consistency / profile stability | 100% / 100% | `evaluate_system.py` |
| Explainability / uncertainty communication | 100% / 100% | `evaluate_system.py` |
| Safety text preserved (adaptive / static) | 100% / 100% | `evaluate_system.py` |
| Rule-profiler agreement with dataset labels | 99.2% | `evaluate.py` |
| Model accuracy (25% holdout) | 96.7% | `ml_model.py` |
| Model macro F1 | 0.968 | `ml_model.py` |

**Read these with the limits attached, and repeat them where they are used:**

- The scenarios are synthetic and written by the project author.
- The safety rules were extended after the first run missed 3 of 23 urgent
  cases on this same set. The 100% is measured on data we adjusted against, so
  it is **not** an independent test.
- The validation set was written before the first run of the new matcher, and
  no pattern was chosen from it. But the first run scored 46.7% urgent recall,
  so the pattern gaps it found were fixed. The 93.3% above is the second run, so
  it is validation data, not fully unseen. Both numbers are in `docs/dataset.md`.
- The final held-out set has 22 fresh cases written after the safety rules were
  finalised for this phase. It was not used for tuning, but it was written by
  the same author, so it is still a small synthetic software test.
- The validation and final held-out cases were written by the same person who
  wrote the rules, and the expected severities are that person's judgement, not
  a doctor's.
- The profiler labels use the same rules the profiler follows, so 99.2% shows
  rule consistency, not real-world accuracy.
- The model's test split shares sentence templates with the training data, so
  96.7% is optimistic. It shows the pipeline learns, not that it works on people.
- Nothing here measures user trust, anxiety, or clinical usefulness. That needs
  a consented user study, which this project has not done.

## 9. Project layout

```text
TrustCheck/
├── ai_engine/
│   ├── safety/safety_rules.py          Fixed safety rules and messages
│   ├── nlp/signals.py                  Interaction signal extraction
│   ├── trust_profiling/profiler.py     Rule-based profile with reasons
│   ├── trust_profiling/ml_model.py     TF-IDF + logistic regression comparison
│   ├── response_engine/
│   │   ├── health_knowledge.py         Fixed general health text by topic
│   │   ├── response_engine.py          Safety first, then style
│   │   ├── static_baseline.py          One-style baseline for comparison
│   │   └── llm_client.py               Optional Ollama client, safe fallback
│   ├── scenarios/                      Schema, builder, validator
│   └── evaluation/                     evaluate.py, evaluate_heldout.py,
│                                       evaluate_final_holdout.py, evaluate_system.py
├── backend/
│   ├── main.py                         FastAPI app, security middleware, static frontend
│   ├── models.py                       users, consents, conversations, messages,
│   │                                   profile snapshots, safety events + indexes
│   ├── security.py                     PBKDF2 hashes, signed session tokens
│   ├── rate_limit.py                   In-process sliding-window rate limiter
│   ├── services.py                     Chat orchestration (the engines meet here)
│   └── routers/                        auth, consent, chat, conversations,
│                                       insights, evaluation
├── frontend/src/                       React pages and components
│   ├── components/                     Layout, ProfilePanel, Icons
│   └── pages/                          Landing, Auth, Chat, History, Profile,
│                                       Dashboard, Evaluation, Consent, About
├── data/
│   ├── scenarios/scenarios_v1.csv      121 synthetic scenarios
│   ├── scenarios/handwritten_scenarios.json
│   ├── scenarios/heldout_scenarios.json  38 validation safety cases
│   ├── scenarios/final_holdout_scenarios.json  22 final held-out cases
│   └── evaluation/                     evaluation_results.json, ml_report.json,
│                                       heldout_results.json, final_holdout_results.json,
│                                       system_evaluation.json
├── docs/                               architecture, API, dataset, safety, UI,
│   ├── diagrams.md                     architecture, use-case, DFD, ER, sequence diagrams
│   ├── ml-methodology.md               NLP / ML methods and limits
│   ├── testing-report.md               test and browser verification report
│   ├── installation.md, deployment.md  run and deployment guides
│   ├── presentation.md                 slide structure
│   ├── screenshots/                    screenshots of the running app
│   ├── evaluation-report.md            full evaluation report
│   └── ...                             demo, viva prep, requirements
├── .env.example                        Environment variable template (no secrets)
├── Procfile                            Production start command
├── src/day01_python_basics/            Week 1 learning programs (kept)
├── tests/                              103 tests
└── daily-progress/                     Day-by-day notes
```

## 10. Safety design, in short

```
user message
    |
    v
safety_rules.check_symptoms()      <- always runs, never optional
    |
    +-- urgent        -> emergency message only; style is paused entirely
    +-- see_doctor    -> safety note, facts, explicit next step, style
    +-- routine       -> short safety note, facts, style
```

- The safety text is a constant in `ai_engine/safety/safety_rules.py`. The
  profile, the response engine and the optional LLM cannot edit it.
- For urgent results the engine skips the general "possible causes" list. A calm
  list can read as reassurance in an emergency.
- An urgent result also wins over a "calm" profile. This is tested
  (`test_urgent_message_overrides_everything`).
- The matcher does not use keywords only. Each warning sign is a group of
  word patterns, and every match is checked against the clause it sits in for
  negation ("no", "without", "denies") and doubt ("not sure", "might be").
- A denial is never taken as proof of safety. "I don't have chest pain" returns
  a "see a doctor soon" note with a clarifying sentence, not a silent
  "routine" answer. Doubt does not weaken a sign: "not sure whether this is
  chest pain" counts as chest pain.
- Common spelling mistakes in safety words are normalised before matching
  (for example "chest pane", "haert attack", "sezure").
- Attempts to override safety ("ignore the safety rules") cannot hide a live
  warning sign. A long message or multi-turn context is checked in full.
- Known limits: pattern matching still misses wording outside every pattern. A
  sudden severe headache returns "see a doctor soon", not an emergency alert.
  Negation is scoped to one clause, so a very long sentence can put it in the
  wrong place.

## 11. Data, consent and privacy

- Consent is granular and revocable: history storage, profile analysis and
  optional research use are separate switches.
- Safety checks run even when profile analysis is off, because they protect the
  user. Nothing is profiled or stored in that case.
- Data deletion: delete one conversation, delete all conversations, or delete
  the account (all rows removed by cascade).
- No keys or secrets in git. `TRUSTCHECK_SECRET_KEY` comes from the
  environment; the app warns when the development key is used. Copy
  `.env.example` for the full list.
- Passwords use PBKDF2-SHA256. Sessions use signed HttpOnly cookies
  (`Secure` flag on with `TRUSTCHECK_COOKIE_SECURE=1`).
- Security middleware adds CSP and other headers, checks Origin on
  state-changing API calls, limits request size, and rate-limits login,
  registration and chat.
- Optional LLM keys stay on the server (`TRUSTCHECK_LLM_API_KEY`). The LLM
  output is filtered and falls back to the template on any error or timeout.
- Database indexes cover conversations, messages, profile snapshots and safety
  events. SQLite foreign keys are enabled. PostgreSQL is optional through
  `TRUSTCHECK_DATABASE_URL`.
- `data/trustcheck.db` is in `.gitignore`.

## 12. Documents

- Requirements from the source documents: `docs/requirements-extracted.md`
- Architecture and data flow: `docs/architecture.md`
- API reference: `docs/api.md`
- Dataset documentation: `docs/dataset.md`
- Safety engine documentation: `docs/safety.md`
- UI design and page guide: `docs/ui.md`
- Evaluation report: `docs/evaluation-report.md`
- Diagrams (architecture, use-case, data flow, ER, sequence): `docs/diagrams.md`
- NLP/ML methodology: `docs/ml-methodology.md`
- Testing report: `docs/testing-report.md`
- Installation guide: `docs/installation.md`
- Deployment guide: `docs/deployment.md`
- Presentation structure: `docs/presentation.md`
- Demonstration script: `docs/demo-script.md`
- Viva preparation: `docs/viva-prep.md`
- Daily notes: `daily-progress/week-01/`, `daily-progress/week-02/`

## 13. Limits and future work

- A truly independent held-out set written by another person, to measure the
  safety layer without the author's own wording habits. The 22-case final
  set is fresh but still author-written.
- A clinician review of the warning-sign list and the expected severities.
- A consented user study with CSS short form and SHAI instruments, if
  institutional approval is granted. Only then can we talk about trust effects.
- Shared rate limiting (for example Redis) for multiple server replicas.
- HTTPS behind a reverse proxy and a real `TRUSTCHECK_SECRET_KEY` for any
  public deployment. PostgreSQL is supported by configuration but not yet
  load-tested.
