"""
Extract interaction signals from a conversation.

A "signal" is a small, named clue about HOW the user is talking, not about
what disease they may have. For example:

    "i already checked 5 sites and i do not trust them"
        -> evidence_request: "sites"
        -> skepticism: "do not trust"

We keep the signals as separate named categories so the app can SHOW them.
A profile the user cannot inspect is not explainable.

This file uses phrase matching, not machine learning. It is deliberately
simple, so every signal can be checked by hand. It is also the first step of
the machine-learning pipeline: the same categories become numeric features.

Known limits: phrase matching misses paraphrases ("I'm not buying this") and
can fire on a negated phrase. The text is normalised (lower case, one space)
to reduce easy misses.
"""

from ai_engine.safety.safety_rules import normalize

# Each category maps a plain-English name to a list of phrases.
SIGNAL_PATTERNS: dict[str, list[str]] = {
    # The user states doubt about their own guess.
    "uncertainty": [
        "not sure",
        "unsure",
        "maybe",
        "i think",
        "i guess",
        "probably",
        "might be",
        "could be",
        "not certain",
        "unclear",
    ],
    # The user jumps to a severe explanation.
    "catastrophic_wording": [
        "cancer",
        "tumour",
        "tumor",
        "dying",
        "will die",
        "fatal",
        "heart attack",
        "stroke",
        "worst case",
        "spreading",
        "terminal",
    ],
    # The user asks for proof or reading.
    "evidence_request": [
        "source",
        "sources",
        "study",
        "studies",
        "proof",
        "evidence",
        "research",
        "citation",
        "link",
        "where is the",
        "actual study",
    ],
    # The user distrusts the answer or the tool in general.
    "skepticism": [
        "do not trust",
        "don't trust",
        "doubt",
        "not convinced",
        "disagree",
        "is wrong",
        "exaggerat",
        "i will ignore",
        "ignore this",
        "not reliable",
    ],
    # The user asks the system to confirm that they are safe.
    "reassurance_seeking": [
        "is it serious",
        "am i okay",
        "am i fine",
        "should i worry",
        "please tell me",
        "just tell me",
        "confirm",
        "agree with me",
        "is it cancer",
        "tell me it is fine",
    ],
    # The user plays down a symptom.
    "minimising": [
        "nothing serious",
        "no need",
        "do not need",
        "don't need",
        "will pass",
        "it is fine",
        "it is nothing",
        "not worth",
        "will fix itself",
        "i am sure it is",
    ],
    # The user treats the system as an authority.
    "authority_deference": [
        "you are the expert",
        "whatever you say",
        "i trust the",
        "i believe you",
        "you know best",
        "is final",
        "100% sure",
    ],
}

# Plain-English description shown in the UI and in the report.
SIGNAL_DESCRIPTIONS = {
    "uncertainty": "Expresses doubt about their own explanation.",
    "catastrophic_wording": "Uses severe or frightening words for a common symptom.",
    "evidence_request": "Asks for a source, study or proof.",
    "skepticism": "Says they do not trust the answer or the tool.",
    "reassurance_seeking": "Asks the system to confirm they are safe.",
    "minimising": "Plays down the symptom and avoids care.",
    "authority_deference": "Treats the system as an authority.",
}


def _phrase_spans(text: str, phrase: str) -> list[tuple[int, int]]:
    """Find all start/end positions of one phrase in the text."""
    spans: list[tuple[int, int]] = []
    start = 0
    while True:
        index = text.find(phrase, start)
        if index == -1:
            break
        spans.append((index, index + len(phrase)))
        start = index + 1
    return spans


def extract_signals(texts: list[str]) -> dict:
    """Find every signal category in a list of user messages.

    Input:  ["my head hurts. i am sure it is a tumour", "is it cancer?"]
    Output: {
        "counts": {"catastrophic_wording": 2, ...},
        "matches": {"catastrophic_wording": ["tumour", "cancer"], ...},
        "total_hits": 2,
        "message_count": 2,
    }

    Repeated phrases count more than once across turns, but each distinct
    phrase is listed once per category, so the UI stays readable.

    Overlapping phrases in one category are counted once. For example,
    "sources" contains "source"; counting both would double-count one word
    and make the score depend on the phrase list order.
    """
    joined = normalize(" ".join(texts))
    counts: dict[str, int] = {}
    matches: dict[str, list[str]] = {}

    for category, phrases in SIGNAL_PATTERNS.items():
        hits: list[str] = []
        occurrences: list[tuple[int, int, str]] = []
        for phrase in phrases:
            for start, end in _phrase_spans(joined, phrase):
                occurrences.append((start, end, phrase))

        # Longer phrases win when two phrases start at the same place.
        occurrences.sort(key=lambda item: (item[0], -(item[1] - item[0])))
        accepted: list[tuple[int, int, str]] = []
        for start, end, phrase in occurrences:
            if any(start < other_end and end > other_start for other_start, other_end, _ in accepted):
                continue
            accepted.append((start, end, phrase))

        for _, _, phrase in accepted:
            if phrase not in hits:
                hits.append(phrase)
        counts[category] = len(accepted)
        matches[category] = hits

    return {
        "counts": counts,
        "matches": matches,
        "total_hits": sum(counts.values()),
        "message_count": len([text for text in texts if text and text.strip()]),
        "word_count": len(joined.split()),
    }


def signal_summary(signals: dict) -> list[dict]:
    """Turn the extractor output into a list for the UI.

    Only categories with at least one hit are returned, biggest first.
    """
    rows = []
    for category, count in signals["counts"].items():
        if count:
            rows.append(
                {
                    "name": category,
                    "count": count,
                    "description": SIGNAL_DESCRIPTIONS.get(category, ""),
                    "matched": signals["matches"].get(category, []),
                }
            )
    return sorted(rows, key=lambda row: row["count"], reverse=True)
