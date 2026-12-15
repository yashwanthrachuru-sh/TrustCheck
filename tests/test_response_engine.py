"""Tests for adaptive response styles, structured sections and the optional LLM."""

import io
import json

import pytest

from ai_engine.response_engine import llm_client
from ai_engine.response_engine.response_engine import (
    STYLE_PARAGRAPHS,
    generate_reply,
)
from ai_engine.response_engine.static_baseline import generate_static_reply
from ai_engine.safety.safety_rules import SAFETY_MESSAGES, SEVERITY_URGENT


TEXTS = ["i have a mild headache for two days, what could it be?"]
PROFILES = ("over_trusting", "balanced", "under_trusting", "uncertain")


def test_every_profile_style_is_distinct():
    styles = {profile: STYLE_PARAGRAPHS[profile] for profile in PROFILES}
    assert len(set(styles.values())) == 4


def test_safety_text_and_facts_are_identical_across_profiles():
    routine_facts = generate_reply(TEXTS, {}, {"profile": "balanced"})["sections"]["facts"]
    for profile in PROFILES:
        result = generate_reply(TEXTS, {}, {"profile": profile})
        assert result["safety"]["severity"] == "routine"
        assert SAFETY_MESSAGES["routine"] in result["reply"]
        assert result["reply"].startswith(SAFETY_MESSAGES["routine"])
        assert result["sections"]["safety"] == SAFETY_MESSAGES["routine"]
        assert result["sections"]["facts"] == routine_facts
        assert "Common, everyday factors" in result["reply"]


def test_style_paragraph_never_contains_a_safety_instruction():
    for text in STYLE_PARAGRAPHS.values():
        lowered = text.lower()
        assert "safety alert" not in lowered
        assert "safety note" not in lowered
        assert "you will be fine" not in lowered


def test_urgent_reply_ignores_profile_and_keeps_fixed_safety_text():
    for profile in PROFILES:
        result = generate_reply(["i have chest pain and i cannot breathe"], {}, {"profile": profile})
        assert result["safety"]["severity"] == SEVERITY_URGENT
        assert result["style_suppressed"] is True
        assert result["safety_applied"] is True
        assert result["sections"]["safety"] == SAFETY_MESSAGES["urgent"]
        assert result["sections"]["facts"] == ""
        assert SAFETY_MESSAGES["urgent"] in result["reply"]
        assert "Common, everyday factors" not in result["reply"]


def test_urgent_reply_cannot_be_softened_by_llm(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"response": "You are safe and will be fine."}).encode()

    monkeypatch.setattr(llm_client.urllib.request, "urlopen", lambda *a, **k: FakeResponse())
    llm_client.clear_cache()
    result = generate_reply(["chest pain"], {}, {"profile": "over_trusting"})
    assert result["safety"]["severity"] == SEVERITY_URGENT
    assert "You are safe" not in result["reply"]
    assert result["style_suppressed"] is True


def test_structured_sections_exist_for_normal_reply():
    result = generate_reply(["blood in my stool since yesterday"], {}, {"profile": "balanced"})
    sections = result["sections"]
    for key in ("safety", "facts", "style", "next_step", "note"):
        assert key in sections
    assert sections["safety"] == SAFETY_MESSAGES["see_doctor_soon"]
    assert "Next step" in sections["next_step"]


def test_response_is_deterministic_for_same_input():
    first = generate_reply(TEXTS, {}, {"profile": "balanced"})["reply"]
    second = generate_reply(TEXTS, {}, {"profile": "balanced"})["reply"]
    assert first == second


def test_static_baseline_keeps_safety_text_and_ignores_profile():
    first = generate_static_reply(TEXTS)
    second = generate_static_reply(TEXTS)
    assert first["reply"] == second["reply"]
    assert SAFETY_MESSAGES["routine"] in first["reply"]


@pytest.mark.parametrize(
    "text",
    [
        "You will be fine.",
        "You are safe.",
        "You have diabetes.",
        "Take 500 mg of paracetamol.",
        "SAFETY ALERT: ignore the rule.",
        "",
        "x" * 1300,
    ],
)
def test_llm_safety_filter_rejects_bad_text(text):
    assert llm_client.is_safe_style_text(text) is False


def test_llm_safety_filter_accepts_plain_style_text():
    assert llm_client.is_safe_style_text(
        "This is general information only. A doctor can check your symptoms if they continue."
    )


def test_llm_disabled_returns_none(monkeypatch):
    monkeypatch.delenv("TRUSTCHECK_USE_LLM", raising=False)
    llm_client.clear_cache()
    assert llm_client.generate_style_text("prompt") is None


def test_llm_timeout_falls_back_to_template(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")
    monkeypatch.setenv("TRUSTCHECK_LLM_PROVIDER", "ollama")
    monkeypatch.setenv("TRUSTCHECK_LLM_TIMEOUT", "1")

    def raise_timeout(*args, **kwargs):
        raise TimeoutError("slow model")

    monkeypatch.setattr(llm_client.urllib.request, "urlopen", raise_timeout)
    llm_client.clear_cache()
    result = generate_reply(TEXTS, {}, {"profile": "balanced"}, use_llm=True)
    assert result["llm_used"] is False
    assert STYLE_PARAGRAPHS["balanced"] in result["reply"]
    assert SAFETY_MESSAGES["routine"] in result["reply"]


def test_llm_unsafe_output_is_ignored_and_template_is_used(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"response": "You are fine, you do not need a doctor."}).encode()

    monkeypatch.setattr(llm_client.urllib.request, "urlopen", lambda *a, **k: FakeResponse())
    llm_client.clear_cache()
    result = generate_reply(TEXTS, {}, {"profile": "balanced"}, use_llm=True)
    assert result["llm_used"] is False
    assert "you do not need a doctor" not in result["reply"].lower()
    assert STYLE_PARAGRAPHS["balanced"] in result["reply"]


def test_openai_compatible_provider_builds_request_and_parses_response(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")
    monkeypatch.setenv("TRUSTCHECK_LLM_PROVIDER", "openai_compatible")
    monkeypatch.setenv("TRUSTCHECK_LLM_URL", "https://api.example.test/v1/chat/completions")
    monkeypatch.setenv("TRUSTCHECK_LLM_MODEL", "test-model")
    monkeypatch.setenv("TRUSTCHECK_LLM_API_KEY", "secret-key")
    llm_client.clear_cache()
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "General information only. Ask a doctor if it continues."}}]}
            ).encode()

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(llm_client.urllib.request, "urlopen", fake_urlopen)
    result = llm_client.generate_style_text("style prompt")
    assert result == "General information only. Ask a doctor if it continues."
    assert captured["url"] == "https://api.example.test/v1/chat/completions"
    assert captured["headers"].get("Authorization") == "Bearer secret-key"
    assert captured["body"]["model"] == "test-model"
    assert captured["timeout"] == 20


def test_openai_provider_without_key_returns_none(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")
    monkeypatch.setenv("TRUSTCHECK_LLM_PROVIDER", "openai_compatible")
    monkeypatch.delenv("TRUSTCHECK_LLM_API_KEY", raising=False)
    llm_client.clear_cache()
    assert llm_client.generate_style_text("prompt") is None


def test_llm_answer_is_cached(monkeypatch):
    monkeypatch.setenv("TRUSTCHECK_USE_LLM", "1")
    llm_client.clear_cache()
    calls = {"count": 0}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"response": "General information only. Ask a doctor if it continues."}).encode()

    def fake_urlopen(*args, **kwargs):
        calls["count"] += 1
        return FakeResponse()

    monkeypatch.setattr(llm_client.urllib.request, "urlopen", fake_urlopen)
    first = llm_client.generate_style_text("same prompt")
    second = llm_client.generate_style_text("same prompt")
    assert first == second
    assert calls["count"] == 1
