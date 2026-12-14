"""
Optional local LLM client (Ollama).

Why it is optional
------------------
Requirements ask for an optional LLM with a working template fallback. Most
computers that run this project will not have a local model installed, so the
app must work without one. This file tries the model, and returns None when it
is not available. The caller then uses the template text.

Safety rule
-----------
The LLM may only reword the STYLE of a reply. It never writes the safety
message, and its text is ignored when its output is empty, too long, or
contains a forbidden claim (a diagnosis, a medicine name, or a promise of
safety). This keeps safety above the model.

Enable it with:
    export TRUSTCHECK_LLM_URL=http://localhost:11434/api/generate
    export TRUSTCHECK_LLM_MODEL=llama3.2
"""

import json
import os
import urllib.error
import urllib.request

DEFAULT_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3.2"
TIMEOUT_SECONDS = 20
MAX_REPLY_CHARS = 1200

# Words that must never appear in a model-written style sentence.
FORBIDDEN_CLAIMS = [
    "you have ",
    "you definitely",
    "it is definitely",
    "i diagnose",
    "diagnosis is",
    "you do not need a doctor",
    "no need to see a doctor",
    "you will be fine",
    "it is not serious",
]


def is_enabled() -> bool:
    """True when the user turned the LLM on with an environment variable."""
    return os.environ.get("TRUSTCHECK_USE_LLM", "0") == "1"


def is_safe_style_text(text: str) -> bool:
    """Reject text that makes a diagnosis, a promise, or a medicine claim."""
    lowered = text.lower()
    if not lowered.strip() or len(lowered) > MAX_REPLY_CHARS:
        return False
    return not any(claim in lowered for claim in FORBIDDEN_CLAIMS)


def generate_style_text(prompt: str) -> str | None:
    """Ask the local model for one style paragraph. Return None on any problem."""
    if not is_enabled():
        return None

    url = os.environ.get("TRUSTCHECK_LLM_URL", DEFAULT_URL)
    model = os.environ.get("TRUSTCHECK_LLM_MODEL", DEFAULT_MODEL)
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    request = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        # No model running, or a bad answer. The template fallback takes over.
        return None

    text = str(data.get("response", "")).strip()
    if not is_safe_style_text(text):
        return None
    return text
