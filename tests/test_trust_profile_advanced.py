"""Advanced tests for trust-profiling improvements.

Covers overlapping phrase counting, contradictory signals, changing patterns,
confidence bounds and tentative wording.
"""

from ai_engine.nlp.signals import extract_signals
from ai_engine.trust_profiling.profiler import analyse_conversation


def test_overlapping_phrases_counted_once():
    signals = extract_signals(["I checked many sources and studies"])
    # "sources" contains "source"; it must count once, not twice.
    assert signals["counts"]["evidence_request"] == 2
    assert signals["matches"]["evidence_request"] == ["sources", "studies"]


def test_repeated_phrase_counts_each_time():
    signals = extract_signals(["show me the study, I want the study"])
    assert signals["counts"]["evidence_request"] == 2


def test_contradictory_signals_return_uncertain():
    result = analyse_conversation(
        [
            "i am sure it is nothing and no need to check, whatever you say",
            "i do not trust this, show me the study",
        ],
        {"confidence_1_10": 10, "sources_checked": 5, "asks_for_source": "yes"},
    )
    assert result["profile"] == "uncertain"
    assert result["evidence"] == "low"
    assert result["confidence"] <= 0.3
    assert any("both directions" in reason.lower() or "both over-trusting" in reason.lower() for reason in result["reasons"])


def test_changing_pattern_is_flagged_and_more_tentative():
    result = analyse_conversation(
        [
            "i am sure it is nothing, no need to check sites, whatever you say",
            "show me the study, i do not trust these sources",
        ],
        {"confidence_1_10": 5, "sources_checked": 3, "asks_for_source": "yes"},
    )
    assert result["trajectory"] == "changing"
    assert result["evidence"] != "strong"
    assert result["confidence"] < 0.95
    assert any("shift between turns" in reason for reason in result["reasons"])


def test_stable_pattern_has_no_changing_flag():
    result = analyse_conversation(
        [
            "i do not trust these sites, show me the study",
            "where is the proof? i doubt this",
        ],
        {"confidence_1_10": 2, "sources_checked": 4, "asks_for_source": "yes"},
    )
    assert result["trajectory"] == "stable"
    assert result["profile"] == "under_trusting"


def test_confidence_is_bounded_and_higher_for_strong_evidence():
    strong = analyse_conversation(
        ["my head hurts, i am sure it is nothing", "no need to check other sites"],
        {"confidence_1_10": 10, "sources_checked": 0, "asks_for_source": "no"},
    )
    weak = analyse_conversation(["my knee feels odd"], {})
    for result in (strong, weak):
        assert isinstance(result["confidence"], float)
        assert 0.0 <= result["confidence"] <= 1.0
    assert strong["confidence"] > weak["confidence"]
    assert weak["profile"] == "uncertain"


def test_single_short_turn_without_numbers_stays_uncertain():
    result = analyse_conversation(["i am sure it is nothing"], {})
    assert result["profile"] == "uncertain"
    assert result["evidence"] == "low"


def test_profile_wording_is_tentative_not_a_diagnosis():
    result = analyse_conversation(
        ["i do not trust these sites, show me the study"],
        {"confidence_1_10": 2, "sources_checked": 4, "asks_for_source": "yes"},
    )
    assert "tentative" in result["method"].lower()
    assert "not a fixed personality" in result["method"].lower()
    assert "not a diagnosis" in result["disclaimer"].lower()
    assert result["trajectory"] in ("single_turn", "stable", "changing")
