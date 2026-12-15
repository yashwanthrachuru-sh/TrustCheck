# Installation and local run guide

Requirements: Python 3.11+ (tested with 3.12), Node.js 18+ (tested with 20),
npm, and a modern browser.

## 1. Get the code

```bash
git clone https://github.com/yashwanthrachuru-sh/TrustCheck.git
cd TrustCheck
```

## 2. Python environment and dependencies

Linux / macOS:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## 3. Build the frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

The build writes `frontend/dist/`. FastAPI serves these files.

## 4. Environment (optional for local use)

```bash
cp .env.example .env
# Edit .env, or export variables in your shell.
# At minimum for production, set TRUSTCHECK_SECRET_KEY.
```

Local defaults use SQLite at `data/trustcheck.db` and a development session
secret. The server warns in the log when the development secret is used.

## 5. Run the app

```bash
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000
```

Open:

- App: <http://localhost:8000/>
- API docs: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/api/health>

### Frontend development mode

```bash
# terminal 1
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000
# terminal 2
cd frontend && npm run dev
```

The dev server runs at <http://localhost:5173> and proxies `/api` to port 8000.

## 6. Run tests and reports

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ai_engine.scenarios.validate_scenarios
.venv/bin/python -m ai_engine.evaluation.evaluate
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout
.venv/bin/python -m ai_engine.evaluation.evaluate_final_holdout
.venv/bin/python -m ai_engine.evaluation.evaluate_system
.venv/bin/python -m ai_engine.trust_profiling.ml_model
```

## 7. Common problems

| Problem | Fix |
|---------|-----|
| `The frontend is not built yet.` | Run `cd frontend && npm install && npm run build`. |
| `No module named pytest` | Use `.venv/bin/python` or install `requirements.txt`. |
| Login does not persist behind HTTPS | Set `TRUSTCHECK_COOKIE_SECURE=1`. |
| Rate limit 429 during a demo | Raise `TRUSTCHECK_RATE_LIMIT_AUTH` / `TRUSTCHECK_RATE_LIMIT_CHAT` locally, or wait 60 seconds. |
| Optional LLM is slow or down | Leave `TRUSTCHECK_USE_LLM=0`; the template reply is always used as fallback. |
