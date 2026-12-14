# TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated Health Symptom Assistant

A working, non-diagnostic health information assistant. It adapts **how** it
explains, based on the user's interaction pattern, and it never adapts **what**
is safe.

Final-year B.Tech (CSM / AI-ML) major project.

> **Status: version 1.0 (working application).** The safety engine, trust
> profiler, adaptive response engine, trained comparison model, FastAPI
> backend, SQLite database, React web app, evaluation dashboard and test suite
> are built and run. Every number in this README comes from our own runs on
> synthetic data, and each one says what produced it.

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
2. A **deterministic safety engine** checks every message first.
3. With consent, an **explainable rule-based profiler** estimates the
   interaction pattern and lists the signals and reasons.
4. A **trained model** (TF-IDF + logistic regression) gives a second opinion,
   shown separately and clearly labelled as a synthetic-data model.
5. The **response engine** builds the reply: fixed safety text first, then
   general health information, then a style paragraph for the profile.
6. A dashboard shows the user's own statistics. An evaluation page shows the
   safety and profile results.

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
| Landing | `/` | Explains the idea, the three profiles and the safety rule |
| Sign in / Sign up | `/signin`, `/register` | Account creation, session cookie |
| Chat | `/chat` | Conversation, live safety alert, profile panel, optional context |
| History | `/history` | Saved conversations, open and delete |
| Dashboard | `/dashboard` | Own statistics: counts, profile mix, safety notices, signals |
| Evaluation | `/evaluation` | Static vs adaptive results, profiler and model numbers, honest limits |
| Privacy | `/privacy` | Consent switches, delete all conversations, delete account |
| About & safety | `/about` | Safety design, limits, what the project does not do |

## 5. Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, React Router, Vite, plain CSS |
| API | FastAPI 0.168, Uvicorn, Pydantic |
| Database | SQLite through SQLAlchemy 2 |
| NLP / ML | scikit-learn (TF-IDF, logistic regression), pandas, NumPy |
| Safety | Hand-written rules, no model involved |
| Auth | PBKDF2-SHA256 password hashes, HMAC-signed session cookie (HttpOnly) |
| Tests | pytest (46 tests) |

## 6. Quick start

### Linux / macOS

```bash
cd TrustCheck
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Build the web app once (needs Node 18 or newer)
cd frontend && npm install && npm run build && cd ..

# Optional: set a real session secret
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
.venv/bin/python -m pytest tests/ -q                       # 46 tests
python3 tests/test_safety_rules.py                         # plain-assert safety checks

.venv/bin/python -m ai_engine.scenarios.scenario_builder    # rebuild the dataset
.venv/bin/python -m ai_engine.scenarios.validate_scenarios  # check dataset quality
.venv/bin/python -m ai_engine.evaluation.evaluate           # static vs adaptive report
.venv/bin/python -m ai_engine.trust_profiling.ml_model      # train and score the model
```

## 8. Results (from our own runs, synthetic data only)

| Measure | Value | Produced by |
|---------|-------|-------------|
| Synthetic scenarios | 121 | `scenario_builder.py` |
| Safety severity agreement | 100% (121/121) | `evaluate.py` |
| Urgent cases detected | 23/23 | `evaluate.py` |
| "Safety must override" cases respected | 69/69 | `evaluate.py` |
| Fixed safety text present word for word | 100% | `evaluate.py` |
| Rule-profiler agreement with dataset labels | 99.2% | `evaluate.py` |
| Model accuracy (25% holdout) | 96.7% | `ml_model.py` |
| Model macro F1 | 0.968 | `ml_model.py` |

**Read these with the limits attached, and repeat them where they are used:**

- The scenarios are synthetic and written by the project author.
- The safety phrase list was extended after the first run missed 3 of 23 urgent
  cases on this same set. The 100% is measured on data we adjusted against, so
  it is **not** an independent test.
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
│   └── evaluation/evaluate.py          Static vs adaptive evaluation
├── backend/
│   ├── main.py                         FastAPI app, static frontend serving
│   ├── models.py                       users, consents, conversations, messages,
│   │                                   profile snapshots, safety events
│   ├── security.py                     PBKDF2 hashes, signed session tokens
│   ├── services.py                     Chat orchestration (the engines meet here)
│   └── routers/                        auth, consent, chat, conversations,
│                                       insights, evaluation
├── frontend/src/                       React pages and components
├── data/
│   ├── scenarios/scenarios_v1.csv      121 synthetic scenarios
│   ├── scenarios/handwritten_scenarios.json
│   └── evaluation/                     evaluation_results.json, ml_report.json
├── docs/                               architecture, API, dataset, demo, viva prep
├── src/day01_python_basics/            Week 1 learning programs (kept)
├── tests/                              46 tests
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
- Known limits: phrase matching misses paraphrases, can fire on other meanings,
  and does not handle negation ("no chest pain" can still fire).

## 11. Data, consent and privacy

- Consent is granular and revocable: history storage, profile analysis and
  optional research use are separate switches.
- Safety checks run even when profile analysis is off, because they protect the
  user. Nothing is profiled or stored in that case.
- Data deletion: delete one conversation, delete all conversations, or delete
  the account (all rows removed by cascade).
- No keys or secrets in git. `TRUSTCHECK_SECRET_KEY` comes from the
  environment; the app warns when the development key is used.
- `data/trustcheck.db` is in `.gitignore`.

## 12. Documents

- Requirements from the source documents: `docs/requirements-extracted.md`
- Architecture and data flow: `docs/architecture.md`
- API reference: `docs/api.md`
- Dataset documentation: `docs/dataset.md`
- Demonstration script: `docs/demo-script.md`
- Viva preparation: `docs/viva-prep.md`
- Daily notes: `daily-progress/week-01/`, `daily-progress/week-02/`

## 13. Limits and future work

- More scenarios with paraphrased, indirect wording, to reduce false negatives.
- Negation handling in the safety layer ("no chest pain").
- A consented user study with CSS short form and SHAI instruments, if
  institutional approval is granted. Only then can we talk about trust effects.
- Postgres instead of SQLite for a multi-user deployment.
- Rate limiting and HTTPS behind a reverse proxy for any public deployment.
