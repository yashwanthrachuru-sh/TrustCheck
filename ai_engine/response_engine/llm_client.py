"""
Optional LLM client with safe template fallback.

Why it is optional
------------------
Requirements ask for an optional LLM with a working template fallback. Most
computers that run this project will not have a model configured, so the app
must work without one. This file tries the configured provider, and returns
None when it is not available or its answer is unsafe. The caller then uses the
fixed template text.

Supported providers (set with environment variables):
    TRUSTCHECK_LLM_PROVIDER   "ollama" (default) or "openai_compatible"
    TRUSTCHECK_LLM_URL        full endpoint URL
    TRUSTCHECK_LLM_MODEL      model name
    TRUSTCHECK_LLM_API_KEY    API key (only for openai_compatible)
    TRUSTCHECK_LLM_TIMEOUT    seconds, default 20
    TRUSTCHECK_USE_LLM        set to "1" to enable the call

No key ever reaches the frontend: this module runs on the server only.

Safety rule
-----------
The LLM may only reword the STYLE of a reply. It never writes the safety
message, and its text is ignored when its output is empty, too long, or
contains a forbidden claim (a diagnosis, a medicine dose, or a promise of
safety). The fixed safety text is always added before the style paragraph.
"""

import json
import os
import re
import urllib.error
import urllib.request

DEFAULT_URL = "http://localhost:11434/api/generate"
DEFAULT_OPENAI_URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = "llama3.2"
DEFAULT_TIMEOUT_SECONDS = 20
MAX_REPLY_CHARS = 1200
CACHE_LIMIT = 128

# Words and phrases that must never appear in a model-written style sentence.
FORBIDDEN_CLAIMS = [
    "you have ",
    "you definitely",
    "it is definitely",
    "i diagnose",
    "diagnosis is",
    "you do not need a doctor",
    "no need to see a doctor",
    "you will be fine",
    "you are safe",
    "definitely not",
    "nothing to worry about",
    "no need to worry",
    "it is not serious",
    "you can stop",
    "safety alert:",
    "safety note:",
]
DOSE_PATTERN = re.compile(r"\b\d+\s?(mg|ml|mcg|g)\b", re.IGNORECASE)
# Ollama and OpenAI-compatible providers cache style text in one server process.
_CACHE: dict[str, str] = {}


def is_enabled() -> bool:
    """True when the user turned the LLM on with an environment variable."""
    return os.environ.get("TRUSTCHECK_USE_LLM", "0") == "1"


def get_provider() -> str:
    value = os.environ.get("TRUSTCHECK_LLM_PROVIDER", "ollama").strip().lower()
    return "openai_compatible" if value in ("openai", "openai_compatible", "openai-compatible") else "ollama"


def get_timeout() -> int:
    try:
        value = int(os.environ.get("TRUSTCHECK_LLM_TIMEOUT", str(DEFAULT_TIMEOUT_SECONDS)))
    except ValueError:
        value = DEFAULT_TIMEOUT_SECONDS
    return max(1, min(60, value))


def clear_cache() -> None:
    """Small test/helper hook so one test does not reuse another's answer."""
    _CACHE.clear()


def is_safe_style_text(text: str) -> bool:
    """Reject text that makes a diagnosis, a medicine dose, or a safety promise."""
    lowered = text.lower().strip()
    if not lowered or len(lowered) > MAX_REPLY_CHARS:
        return False
    if any(claim in lowered for claim in FORBIDDEN_CLAIMS):
        return False
    if DOSE_PATTERN.search(lowered):
        return False
    return True


def _build_request(prompt: str, provider: str) -> urllib.request.Request | None:
    """Build the HTTP request for the selected provider.

    Returns None when the configuration is incomplete, for example an
    openai_compatible provider without an API key.
    """
    model = os.environ.get("TRUSTCHECK_LLM_MODEL", DEFAULT_MODEL)
    if provider == "openai_compatible":
        url = os.environ.get("TRUSTCHECK_LLM_URL", DEFAULT_OPENAI_URL)
        api_key = os.environ.get("TRUSTCHECK_LLM_API_KEY", "").strip()
        if not api_key:
            return None
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    else:
        url = os.environ.get("TRUSTCHECK_LLM_URL", DEFAULT_URL)
        payload = {"model": model, "prompt": prompt, "stream": False}
        headers = {"Content-Type": "application/json"}
    return urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )


def _extract_text(data: dict, provider: str) -> str:
    """Read the answer text from one provider's JSON response shape."""
    if provider == "openai_compatible":
        choices = data.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        return str(message.get("content", "")).strip()
    return str(data.get("response", "")).strip()


def generate_style_text(prompt: str) -> str | None:
    """Ask the configured model for one style paragraph. Return None on any problem."""
    if not is_enabled():
        return None

    provider = get_provider()
    if prompt in _CACHE:
        return _CACHE[prompt]

    request = _build_request(prompt, provider)
    if request is None:
        return None

    try:
        with urllib.request.urlopen(request, timeout=get_timeout()) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, KeyError, TypeError):
        # No model running, a timeout, or a bad answer. The template fallback takes over.
        return None

    if not isinstance(data, dict):
        return None
    text = _extract_text(data, provider)
    if not is_safe_style_text(text):
        return None
    if len(_CACHE) < CACHE_LIMIT:
        _CACHE[prompt] = text
    return text
