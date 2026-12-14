"""Tests for the signal extractor, the trust profiler and the response engine.

Run:  .venv/bin/python -m pytest tests/test_profiler.py -q
"""

import pandas as pd

from ai_engine.nlp.signals import extract_signals, signal_summary
from ai_engine.response_engine.response_engine import generate_reply
from ai_engine.response_engine.static_baseline import generate_static_reply
from ai_engine.safety.safety_rules import SAFETY_MESSAGES
from ai_engine.trust_profiling.profiler import analyse_conversation, profile_from_scenario


# ---------------------------------------------------------------- signals ----
def test_signals_are_case_insensitive():
    signals = extract_signals(["I DO NOT TRUST THIS, SHOW ME THE STUDY"])
    assert signals["counts"]["skepticism"] >= 1
    assert signals["counts"]["evidence_request"] >= 1


def test_signals_ignore_empty_turns():
    signals = extract_signals(["", "   "])
    assert signals["word_count"] == 0
    assert signals["message_count"] == 0


def test_summary_is_sorted_by_count():
    signals = extract_signals(["not sure. maybe. i doubt this, where is the study?"])
    summary = signal_summary(signals)
    counts = [row["count"] for row in summary]
    assert counts == sorted(counts, reverse=True)


# --------------------------------------------------------------- profiler ----
def test_over_trusting_case():
    result = analyse_conversation(
        ["my head hurts, i am sure it is nothing", "no need to check other sites"],
        {"confidence_1_10": 10, "sources_checked": 0, "asks_for_source": "no"},
    )
    assert result["profile"] == "over_trusting"
    assert result["evidence"] in ("moderate", "strong")


def test_under_trusting_case():
    result = analyse_conversation(
        ["i do not trust these sites, none of them agree", "show me the actual study"],
        {"confidence_1_10": 2, "sources_checked": 5, "asks_for_source": "yes"},
    )
    assert result["profile"] == "under_trusting"


def test_balanced_case():
    result = analyse_conversation(
        ["mild headache for two days, what are the general causes?", "i will check one more site"],
        {"confidence_1_10": 5, "sources_checked": 2, "asks_for_source": "yes"},
    )
    assert result["profile"] == "balanced"


def test_short_message_stays_uncertain():
    result = analyse_conversation(["my knee feels odd"], {})
    assert result["profile"] == "uncertain"
    assert result["evidence"] == "low"


def test_no_text_stays_uncertain():
    result = analyse_conversation([], {})
    assert result["profile"] == "uncertain"


def test_method_is_not_called_machine_learning():
    result = analyse_conversation(["i have a mild headache, not sure why"], {"confidence_1_10": 5, "sources_checked": 1})
    assert "not a trained model" in result["method"].lower()
    assert "diagnosis" in result["disclaimer"].lower()


def test_profiler_reasons_are_present():
    result = analyse_conversation(
        ["i doubt this, i checked five sites"], {"confidence_1_10": 3, "sources_checked": 5, "asks_for_source": "yes"}
    )
    assert result["reasons"]
    assert all(isinstance(reason, str) for reason in result["reasons"])


def test_profiler_runs_on_dataset_rows():
    frame = pd.read_csv("data/scenarios/scenarios_v1.csv", keep_default_na=False)
    result = profile_from_scenario(frame.iloc[0])
    assert result["profile"] in ("over_trusting", "balanced", "under_trusting", "uncertain")


# ---------------------------------------------------------------- replies ----
def test_urgent_reply_has_no_calm_list():
    reply = generate_reply(
        ["i have chest pain and i cannot breathe"],
        {},
        {"profile": "over_trusting"},
    )
    assert reply["safety"]["severity"] == "urgent"
    assert reply["style_suppressed"] is True
    assert "Common, everyday factors" not in reply["reply"]
    assert SAFETY_MESSAGES["urgent"] in reply["reply"]


def test_safety_text_is_intact_for_every_profile():
    for profile in ("over_trusting", "balanced", "under_trusting", "uncertain"):
        reply = generate_reply(["blood in my stool since yesterday"], {}, {"profile": profile})
        assert SAFETY_MESSAGES["see_doctor_soon"] in reply["reply"]
        assert reply["reply"].startswith("SAFETY NOTE")


def test_style_differs_between_profiles():
    texts = ["i have a mild headache for two days, what could it be?"]
    over = generate_reply(texts, {}, {"profile": "over_trusting"})["reply"]
    under = generate_reply(texts, {}, {"profile": "under_trusting"})["reply"]
    assert over != under
    # The facts must be the same in both replies.
    assert "Common, everyday factors" in over and "Common, everyday factors" in under


def test_static_reply_ignores_profile():
    texts = ["i have a mild headache for two days"]
    first = generate_static_reply(texts)["reply"]
    second = generate_static_reply(texts)["reply"]
    assert first == second
    assert "I hope this helps" in first
