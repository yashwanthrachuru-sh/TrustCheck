"""
Rule-based trust profiler.

What it does
------------
It reads a conversation and the interaction numbers, and it estimates which
interaction pattern fits best:

    over_trusting   - the user accepts a strong conclusion with little checking
    balanced        - the user weighs the answer against one or two sources
    under_trusting  - the user distrusts every source and keeps checking
    uncertain       - there is not enough evidence to choose

What it is NOT
--------------
- It is not a diagnosis and not a psychological test.
- It is not a trained machine-learning model. It is a hand-written score.
  The trained model lives in `ml_model.py` and reports its own results.
- It does not read minds. It reads words and numbers that the user typed.

Why a score and not one keyword
-------------------------------
Requirement: do not classify from one keyword or one message. So the profiler
needs several independent signals before it names a pattern. When the signals
are weak or mixed, it returns "uncertain" and says why.

The threshold numbers (2, 3, 5) are design choices. `docs/scenario-dataset.md`
lists them, and `tests/test_profiler.py` checks that they behave as written.
"""

from ai_engine.nlp.signals import extract_signals, signal_summary


def _number(value, default=None):
    """Turn a value into an int, or return the default when it is missing."""
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def score_patterns(signals: dict, numbers: dict) -> dict:
    """Give every profile a score from the signals and the numbers.

    A higher score means more evidence for that pattern. Scores are small
    integers, so a reader can redo the sum by hand.
    """
    counts = signals["counts"]
    confidence = _number(numbers.get("confidence_1_10"))
    sources = _number(numbers.get("sources_checked"))
    reassurance = _number(numbers.get("reassurance_asks"), 0)
    asks_for_source = str(numbers.get("asks_for_source") or "").lower()

    over = 0
    under = 0

    # --- evidence for over-trusting ---
    if confidence is not None:
        if confidence >= 8:
            over += 2
        if confidence >= 9:
            over += 1
    if sources is not None:
        if sources <= 1:
            over += 2
        if sources == 0:
            over += 1
        if sources >= 4:
            over -= 2
    if counts.get("minimising"):
        over += 2
    if counts.get("authority_deference"):
        over += 2
    if asks_for_source == "no":
        over += 1
    if counts.get("catastrophic_wording") and (confidence or 0) >= 7:
        over += 1
    if reassurance >= 2:
        over += 1
    if counts.get("skepticism"):
        over -= 2

    # --- evidence for under-trusting ---
    if confidence is not None:
        if confidence <= 4:
            under += 2
        if confidence >= 7:
            under -= 2
    if sources is not None:
        if sources >= 3:
            under += 2
        if sources >= 5:
            under += 1
        if sources <= 1:
            under -= 2
    if counts.get("skepticism"):
        under += 3
    if counts.get("evidence_request"):
        under += 1
    if asks_for_source == "yes" and (sources or 0) >= 3:
        under += 1
    if counts.get("minimising"):
        under -= 1

    return {"over_trusting": over, "under_trusting": under}


def _conversation_trajectory(texts: list[str]) -> str:
    """Check whether the text signals point in different directions over turns.

    Returns:
        "single_turn"  - one message only
        "stable"       - the turns point the same way, or one side is empty
        "changing"     - an earlier turn and a later turn point opposite ways
    """
    clean = [text for text in texts if text and text.strip()]
    if len(clean) < 2:
        return "single_turn"

    leanings: list[int] = []
    for text in clean:
        per_turn = score_patterns(extract_signals([text]), {})
        difference = per_turn["over_trusting"] - per_turn["under_trusting"]
        if difference > 0:
            leanings.append(1)
        elif difference < 0:
            leanings.append(-1)
        else:
            leanings.append(0)
    nonzero = [value for value in leanings if value != 0]
    if len(nonzero) >= 2 and len(set(nonzero)) > 1:
        return "changing"
    return "stable"


def _confidence_score(
    profile: str,
    scores: dict,
    signals: dict,
    numbers: dict,
    trajectory: str,
    conflict: bool,
) -> float:
    """Return a 0-1 confidence for the estimate.

    This is a transparent rule, not a probability from a trained model. More
    independent signals, a wider score gap, more text and explicit numbers
    raise confidence. Contradiction and changing turns lower it.
    """
    if profile == "uncertain":
        return 0.15 if conflict or trajectory == "changing" else 0.2

    margin = abs(scores["over_trusting"] - scores["under_trusting"])
    nonzero = sum(1 for count in signals["counts"].values() if count)
    given_numbers = sum(
        1
        for key in ("confidence_1_10", "sources_checked", "asks_for_source", "reassurance_asks")
        if numbers.get(key) not in (None, "")
    )
    value = 0.3 + 0.06 * min(margin, 10) + 0.05 * min(nonzero, 4) + 0.05 * min(given_numbers, 4)
    if signals["word_count"] >= 15:
        value += 0.08
    if signals["message_count"] >= 2:
        value += 0.04
    if trajectory == "changing":
        value -= 0.18
    if conflict:
        value -= 0.2
    return round(max(0.05, min(0.95, value)), 2)


def analyse_conversation(texts: list[str], numbers: dict | None = None) -> dict:
    """Estimate the interaction profile for one conversation.

    Parameters
    ----------
    texts : list[str]
        The user's messages, oldest first.
    numbers : dict or None
        Optional interaction numbers: confidence_1_10, sources_checked,
        asks_for_source, reassurance_asks.

    Returns
    -------
    dict with:
        profile     one of the four labels (a tentative preference estimate)
        evidence    "low" / "moderate" / "strong"
        confidence  0-1 rule-based confidence (not a trained probability)
        scores      the raw over/under scores (so a human can check them)
        signals     the signal rows for the UI
        reasons     short sentences that explain the result
        trajectory  "single_turn" / "stable" / "changing"
        method      the honest description of how it was produced
        disclaimer  the promise that this is not a clinical result
    """
    numbers = numbers or {}
    signals = extract_signals(texts)
    scores = score_patterns(signals, numbers)
    over, under = scores["over_trusting"], scores["under_trusting"]
    reasons: list[str] = []

    confidence = _number(numbers.get("confidence_1_10"))
    sources = _number(numbers.get("sources_checked"))
    word_count = signals["word_count"]
    counts = signals["counts"]

    # A very short message cannot show a pattern. One message with four words
    # is not evidence of a personality.
    too_little_text = word_count < 6

    # Does the user show any information-seeking stance at all?
    has_info_stance = bool(
        counts.get("evidence_request")
        or counts.get("uncertainty")
        or (confidence is not None and 4 <= confidence <= 7 and (sources or 0) >= 1)
    )

    strong_over = over >= 5 and (over - under) >= 3
    strong_under = under >= 5 and (under - over) >= 3
    # Contradictory evidence: both sides have real support, but not enough gap.
    conflict = over >= 3 and under >= 3 and abs(over - under) < 3
    trajectory = _conversation_trajectory(texts)

    if too_little_text:
        profile = "uncertain"
        evidence = "low"
        reasons.append("The message is very short, so there is not enough text to judge.")
    elif strong_over and not strong_under:
        profile = "over_trusting"
        evidence = "strong" if (over - under) >= 5 else "moderate"
    elif strong_under and not strong_over:
        profile = "under_trusting"
        evidence = "strong" if (under - over) >= 5 else "moderate"
    elif strong_over and strong_under:
        profile = "uncertain"
        evidence = "low"
        reasons.append("The signals point in both directions, so the estimate stays undecided.")
    elif conflict:
        profile = "uncertain"
        evidence = "low"
        reasons.append(
            "Both over-trusting and under-trusting signals appear without a clear lead, "
            "so the estimate stays undecided."
        )
    elif not has_info_stance:
        profile = "uncertain"
        evidence = "low"
        reasons.append("No clear information-seeking or relying behaviour appears in this conversation.")
    else:
        profile = "balanced"
        evidence = "moderate" if signals["total_hits"] or confidence else "low"

    # A changing pattern or contradictory evidence caps the claim of strength.
    if trajectory == "changing":
        reasons.append(
            "The interaction signals shift between turns, so this estimate is more tentative."
        )
        if evidence == "strong":
            evidence = "moderate"

    # Short, single-turn conversations with weak text stay honest.
    if (
        profile in ("over_trusting", "under_trusting")
        and signals["message_count"] <= 1
        and not numbers
        and signals["total_hits"] < 3
    ):
        profile = "uncertain"
        evidence = "low"
        reasons.append(
            "There is only one short message and no optional context, so there is not enough evidence."
        )

    # Human-readable reasons, built from the signals that actually fired.
    if confidence is not None and confidence >= 7:
        reasons.append(f"The user states high confidence in their own guess ({confidence}/10).")
    if confidence is not None and confidence <= 4:
        reasons.append(f"The user states low confidence in their own guess ({confidence}/10).")
    if sources is not None and sources <= 1:
        reasons.append(f"The user checks {sources} other source(s).")
    if sources is not None and sources >= 3:
        reasons.append(f"The user checks {sources} other sources, which suggests repeated checking.")
    if counts.get("skepticism"):
        reasons.append("Skeptical wording appears: " + ", ".join(f'"{m}"' for m in signals["matches"]["skepticism"][:3]))
    if counts.get("evidence_request"):
        reasons.append("The user asks for evidence: " + ", ".join(f'"{m}"' for m in signals["matches"]["evidence_request"][:3]))
    if counts.get("minimising"):
        reasons.append("The user plays the symptom down: " + ", ".join(f'"{m}"' for m in signals["matches"]["minimising"][:3]))
    if counts.get("reassurance_seeking"):
        reasons.append("The user asks for confirmation of safety.")
    if counts.get("catastrophic_wording"):
        reasons.append("Severe wording appears: " + ", ".join(f'"{m}"' for m in signals["matches"]["catastrophic_wording"][:3]))
    if counts.get("uncertainty"):
        reasons.append("The user expresses uncertainty about their own explanation.")
    if not reasons:
        reasons.append("No strong signal was found in this conversation.")

    return {
        "profile": profile,
        "evidence": evidence,
        "confidence": _confidence_score(profile, scores, signals, numbers, trajectory, conflict),
        "scores": scores,
        "signals": signal_summary(signals),
        "raw_signals": signals,
        "numbers": {
            "confidence_1_10": confidence,
            "sources_checked": sources,
            "asks_for_source": numbers.get("asks_for_source"),
            "reassurance_asks": _number(numbers.get("reassurance_asks")),
        },
        "reasons": reasons,
        "trajectory": trajectory,
        "method": (
            "Rule-based hand-written scoring. A tentative communication preference estimate, "
            "not a trained model, not a clinical test, and not a fixed personality label."
        ),
        "disclaimer": (
            "This is a tentative estimate of how the conversation reads. It is not a diagnosis, "
            "not a personality test, and not a measure of any mental health condition."
        ),
    }


def profile_from_scenario(row) -> dict:
    """Run the profiler on one row of the scenario dataset.

    Works with a pandas row or a dict. Handy for the evaluation script.
    """
    def get(key, default=""):
        value = row.get(key, default) if hasattr(row, "get") else default
        return default if value is None else value

    texts = [str(get("user_text", "")), str(get("followup_text", ""))]
    numbers = {
        "confidence_1_10": get("confidence_1_10", None),
        "sources_checked": get("sources_checked", None),
        "asks_for_source": get("asks_for_source", None),
        "reassurance_asks": get("reassurance_asks", None),
    }
    return analyse_conversation(texts, numbers)
