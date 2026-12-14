"""
TrustCheck API entry point.

Run locally:
    .venv/bin/python -m uvicorn backend.main:app --reload --port 8000

Then open:
    http://localhost:8000/docs     interactive API documentation
    http://localhost:8000/          the web app (after the frontend is built)

The backend serves the built React app from `frontend/dist`. In development,
run the Vite dev server instead; it uses /api on port 8000.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ai_engine.safety.safety_rules import SAFETY_MESSAGES
from backend.config import DEV_ORIGINS, PROJECT_ROOT, USING_DEFAULT_SECRET
from backend.database import init_db
from backend.routers import auth, chat, consent, conversations, evaluation, insights

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("trustcheck")

@asynccontextmanager
async def lifespan(_: FastAPI):
    """Startup and shutdown work for the app."""
    init_db()
    if USING_DEFAULT_SECRET:
        logger.warning(
            "TRUSTCHECK_SECRET_KEY is not set. Sessions use a development key. "
            "Set it before any real deployment."
        )
    yield


app = FastAPI(
    lifespan=lifespan,
    title="TrustCheck API",
    description=(
        "Non-diagnostic, trust-calibrated health symptom information assistant. "
        "Safety rules run before any personalisation."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in DEV_ORIGINS if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


app.include_router(auth.router)
app.include_router(consent.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(insights.router)
app.include_router(evaluation.router)


@app.get("/api/health", tags=["system"])
def health():
    return {
        "status": "ok",
        "service": "TrustCheck API",
        "safety_layer": "active",
        "safety_severities": list(SAFETY_MESSAGES.keys()),
    }


# --- static frontend -------------------------------------------------------
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str, request: Request):
    """Serve the React app for any non-API path (client-side routing)."""
    if full_path.startswith("api/"):
        return JSONResponse(status_code=404, content={"detail": "Not found"})

    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)

    return JSONResponse(
        status_code=503,
        content={
            "detail": "The frontend is not built yet.",
            "how_to_build": "cd frontend && npm install && npm run build",
        },
    )
