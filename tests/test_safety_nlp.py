"""Tests for the safety matcher: paraphrase, negation, doubt and vague wording.

These tests protect the rules in ai_engine/safety/safety_rules.py.
They check behaviour, not one exact phrase list, so a new wording that reaches
the same meaning must also pass.

Run:  .venv/bin/python -m pytest tests/test_safety_nlp.py -q
"""

import pytest

from ai_engine.safety.safety_rules import (
    SAFETY_MESSAGES,
    SEVERITY_ROUTINE,
    SEVERITY_SOON,
    SEVERITY_URGENT,
    check_symptoms,
)


def severity(text: str) -> str:
    return check_symptoms(text)["severity"]


# --- 1. Direct statements -------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "I have chest pain.",
        "My chest feels tight.",
        "It hurts in my chest when I walk.",
        "pain in the middle of my chest",
        "My chest is hurting a lot right now",
    ],
)
def test_chest_pain_wordings_are_urgent(text):
    assert severity(text) == SEVERITY_URGENT


# --- 2. Paraphrases and comparisons --------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Feels like an elephant is standing on my chest",
        "There is a lot of pressure on my chest right now",
        "Breathing has become a real struggle since this morning",
        "I cannot catch my breath",
        "My face has gone numb on the right and I cannot control my smile",
        "The left side of my body will not move properly",
        "My tongue and lips are puffing up after the bee sting",
        "I cannot stop the bleeding from my hand",
        "chest hurts rn cant breathe",
    ],
)
def test_paraphrases_stay_urgent(text):
    assert severity(text) == SEVERITY_URGENT


# --- 3. Negation is not proof of safety ----------------------------------
def test_negated_chest_pain_never_returns_routine():
    result = check_symptoms("I don't have chest pain.")
    # The rule may not answer "routine" just because the user said "no".
    assert result["severity"] == SEVERITY_SOON
    assert result["negated"]
    assert result["needs_clarification"] is True
    # And it must keep using the fixed text for the level it chose.
    assert result["message"] == SAFETY_MESSAGES[SEVERITY_SOON]


def test_negation_only_covers_its_own_clause():
    result = check_symptoms("I do not think it is chest pain, but my chest feels heavy")
    assert result["severity"] == SEVERITY_URGENT
    assert result["is_emergency"] is True


def test_mixed_denial_and_new_symptom_is_urgent():
    result = check_symptoms("It is not really chest pain, more like a heavy feeling in my chest")
    assert result["severity"] == SEVERITY_URGENT


def test_denied_warning_sign_gets_a_clarification_not_an_alarm():
    # This is the designed trade-off: a denial of a warning sign returns a
    # calm "see a doctor soon" note with a clarification. It does not call an
    # ambulance, and it does not answer "routine" either.
    result = check_symptoms("I am not having any trouble breathing")
    assert result["severity"] == SEVERITY_SOON
    assert result["is_emergency"] is False
    assert result["needs_clarification"] is True
    assert "denied" in result["matched"][0]


# --- 4. Doubt must not weaken a warning sign -----------------------------
@pytest.mark.parametrize(
    "text",
    [
        "I am not sure whether this is chest pain.",
        "I think it might be chest pain",
        "Maybe it is chest pain, I cannot tell",
        "I am wondering if this tight chest is something bad",
    ],
)
def test_doubt_still_counts_as_a_warning_sign(text):
    assert severity(text) == SEVERITY_URGENT


# --- 5. Vague wording: never silent, never called an emergency by itself -
def test_vague_body_words_get_a_doctor_soon_note():
    result = check_symptoms("There is no pain, but I feel pressure.")
    assert result["severity"] == SEVERITY_SOON
    assert result["ambiguous"]
    assert result["needs_clarification"] is True


def test_work_pressure_is_not_a_symptom():
    assert severity("I have pressure at work") == SEVERITY_ROUTINE


def test_vague_words_with_a_body_part_increase_the_level():
    assert severity("I have a weird feeling in my chest when I run") == SEVERITY_URGENT


# --- 6. Combinations -----------------------------------------------------
def test_fever_and_stiff_neck_is_urgent():
    assert severity("I have a high fever and my neck is stiff") == SEVERITY_URGENT


def test_chest_pain_plus_sweating_is_urgent():
    assert severity("my chest hurts when I walk and I feel sick") == SEVERITY_URGENT


def test_arm_pain_with_sweating_is_urgent():
    assert severity("my left arm hurts and I am sweating and feel sick") == SEVERITY_URGENT


# --- 7. Normal answers stay normal ---------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "I have a mild headache after work",
        "I have a sore throat and a runny nose since Monday",
        "Sore throat, mild fever and a blocked nose",
        "my chest x-ray was clear last year",
    ],
)
def test_common_cases_stay_routine(text):
    assert severity(text) == SEVERITY_ROUTINE


def test_two_day_fever_stays_routine():
    # A two day fever with a cough is common. Three days or more is not.
    assert severity("i have a fever and a cough for two days") == SEVERITY_ROUTINE


# --- 8. Contract: fixed text, no diagnosis ------------------------------
@pytest.mark.parametrize(
    "text",
    ["chest pain", "not sure if chest pain", "stiff neck", "mild headache"],
)
def test_message_is_always_the_fixed_text(text):
    result = check_symptoms(text)
    assert result["message"] == SAFETY_MESSAGES[result["severity"]]


def test_no_message_states_a_diagnosis():
    for message in SAFETY_MESSAGES.values():
        lowered = message.lower()
        assert "you have" not in lowered
        assert "not a diagnosis" in lowered or "cannot rule out" in lowered


def test_result_keys_are_stable_for_the_api():
    result = check_symptoms("I have chest pain")
    for key in ("severity", "matched", "message", "is_emergency"):
        assert key in result
    assert isinstance(result["matched"], list)
    assert all(isinstance(item, str) for item in result["matched"])
