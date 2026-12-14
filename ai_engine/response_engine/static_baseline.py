"""
The static baseline: a "one style for everyone" assistant.

Why we need it
--------------
The project compares an adaptive assistant with a normal, static one. The
baseline gives the SAME general health information and uses the SAME safety
layer, but it ignores the interaction profile. It always answers in one fixed
style.

That is a fair comparison: the only difference is adaptation. If we also
removed safety from the baseline, any safety difference would come from the
safety layer, not from adaptation.

This file is for evaluation. The real app uses `response_engine.py`.
"""

from ai_engine.response_engine.health_knowledge import find_topic
from ai_engine.response_engine.response_engine import build_general_info
from ai_engine.safety.safety_rules import SEVERITY_URGENT, check_symptoms

# One fixed style paragraph for every user.
FIXED_STYLE = (
    "I hope this helps. Remember that this is general information and that you should "
    "see a doctor if you are worried."
)


def generate_static_reply(texts: list[str]) -> dict:
    """Build a reply with no profile and no adaptation."""
    joined = " ".join(text for text in texts if text)
    safety = check_symptoms(joined)
    topic = find_topic(joined)

    if safety["severity"] == SEVERITY_URGENT:
        return {
            "reply": f"{safety['message']}\n\nI will not give a general list of causes here.",
            "safety": safety,
            "topic": topic["label"],
            "style_name": "Fixed style",
        }

    return {
        "reply": f"{safety['message']}\n\n{build_general_info(topic)}\n\n{FIXED_STYLE}",
        "safety": safety,
        "topic": topic["label"],
        "style_name": "Fixed style",
    }
