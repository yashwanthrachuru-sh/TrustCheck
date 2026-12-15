"""
The response engine: safety first, then style.

Order of work for one user message
----------------------------------
1. SAFETY. Check every user turn with the safety module. The safety text is
   fixed and is placed FIRST in the reply.
2. FACTS. Pick general health information from `health_knowledge.py`. The
   facts are the same for every user, because facts do not change with style.
3. STYLE. Add a style paragraph that fits the interaction profile. The style
   may change how we explain. It may not change what we say is safe.

For an URGENT safety result, step 2 and 3 are skipped. The user gets the
emergency message and one short, plain instruction. We do not add general
"possible causes" to an emergency reply, because a long calm list can read as
reassurance. This is the strongest form of "safety wins".

The reply is assembled from a dict, so the API can return each part
separately for the UI and the evaluation dashboard.
"""

from ai_engine.response_engine.health_knowledge import find_topic
from ai_engine.safety.safety_rules import (
    AMBIGUOUS_NOTE,
    CLARIFY_NOTE,
    SEVERITY_URGENT,
    check_symptoms,
)
from ai_engine.response_engine import llm_client

# ---------------------------------------------------------------------------
# Style paragraphs. Same facts, different tone.
# ---------------------------------------------------------------------------
STYLE_PARAGRAPHS = {
    "over_trusting": (
        "How to read this: I am a general information tool, not a verdict. A confident "
        "answer from me is still only a starting point, and certainty is not the same as "
        "safety. I cannot examine you or rule out a serious cause. The most useful next "
        "step is one check with a person who can examine you if the symptom continues. "
        "You do not need to collect more online answers first."
    ),
    "balanced": (
        "How to use this: compare this with one or two trusted sources, and keep a short "
        "note of how long the symptom lasts and what makes it better or worse. The "
        "information above is general and may not fit your case. If the symptom continues "
        "or gets worse, a doctor can examine you properly."
    ),
    "under_trusting": (
        "How this answer was built, so you can check it: (1) I matched the words in your "
        "message to a general symptom topic. (2) I used fixed general health text, not a "
        "disease model. (3) I did not rank diseases, because that would be a guess. "
        "Limits: I have no examination, no tests, and no history, so this can be wrong for "
        "your case. What would change the answer: the duration, fever, pain that wakes "
        "you, or a new symptom. Those are reasons to see a professional, not reasons to "
        "keep searching online."
    ),
    "uncertain": (
        "I do not have enough detail to say much yet. Three short answers would help: "
        "how long has it lasted, does anything make it better or worse, and is there "
        "fever or pain that wakes you? I will still give general information only."
    ),
}

# One-line style label for the UI.
STYLE_NAMES = {
    "over_trusting": "Calm, bounded, and clear about limits",
    "balanced": "Informative and evidence-aware",
    "under_trusting": "Transparent reasoning and stated limits",
    "uncertain": "Asks for a little more detail",
}


def _bullet_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def build_general_info(topic: dict) -> str:
    """The factual part of a routine or 'see a doctor soon' reply."""
    return (
        f"General information about {topic['label']}:\n"
        f"Common, everyday factors can include:\n{_bullet_list(topic['factors'])}\n\n"
        f"Low-risk things people often try:\n{_bullet_list(topic['self_care'])}\n\n"
        f"Get professional help if {topic['get_help']}"
    )


def style_prompt(profile: str, topic: dict) -> str:
    """The prompt used when an optional local LLM is enabled.

    The prompt asks for style only, and states the safety rule. If the model
    answers badly, `llm_client` rejects the text and we keep the template.
    """
    return (
        "You rewrite one short paragraph of a health information reply.\n"
        "Rules: never diagnose, never name a medicine or dose, never promise the person is safe, "
        "never remove the safety warning, do not add new medical facts.\n"
        f"Interaction style: {profile}.\n"
        f"Topic: {topic['label']}.\n"
        "Write 3 sentences of style guidance only."
    )


def generate_reply(
    texts: list[str],
    numbers: dict | None = None,
    profile_result: dict | None = None,
    use_llm: bool | None = None,
) -> dict:
    """Build one reply from the safety result, the facts and the profile.

    Parameters
    ----------
    texts : list[str]
        User messages, oldest first. All of them are checked for safety.
    numbers : dict | None
        Interaction numbers (confidence, sources, and so on).
    profile_result : dict | None
        Output of the trust profiler. If None, a neutral style is used.
    use_llm : bool | None
        Try the optional model for the style paragraph. None means "use it only
        when the environment enables it".
    """
    if use_llm is None:
        use_llm = llm_client.is_enabled()

    joined = " ".join(text for text in texts if text)
    safety = check_symptoms(joined)
    topic = find_topic(joined)
    profile = (profile_result or {}).get("profile", "uncertain")
    if profile not in STYLE_PARAGRAPHS:
        profile = "uncertain"

    # --- urgent: safety only, no calm list, no style ---
    if safety["severity"] == SEVERITY_URGENT:
        instruction = (
            "I will not give a general list of causes here, because that could make "
            "an emergency look less serious. Please get help now. If you are with "
            "someone, ask them to stay with you."
        )
        return {
            "reply": f"{safety['message']}\n\n{instruction}",
            "safety": safety,
            "topic": topic["label"],
            "profile": profile,
            "style_name": "Safety override: style is paused",
            "safety_applied": True,
            "style_suppressed": True,
            "numbers": numbers or {},
            "sections": {
                "safety": safety["message"],
                "facts": "",
                "style": "",
                "instruction": instruction,
            },
            "sources": [
                "Fixed safety rule set (ai_engine/safety/safety_rules.py)",
                "General emergency guidance: call your local emergency number",
            ],
        }

    # --- normal path: facts, then style ---
    facts = build_general_info(topic)
    style_text = STYLE_PARAGRAPHS[profile]
    used_llm = False

    if use_llm:
        model_text = llm_client.generate_style_text(style_prompt(profile, topic))
        if model_text:
            # The model may only add its paragraph; the safety text and the
            # facts above stay exactly as written.
            style_text = model_text.strip()
            used_llm = True

    reply = f"{safety['message']}\n\n{facts}\n\n{style_text}"
    next_step = ""

    # For 'soon', make the next step explicit and first in the advice.
    if safety["severity"] == "see_doctor_soon":
        next_step = "Next step: contact a doctor or clinic in the next day or two."
        reply += f"\n\n{next_step}"

    # A denied or vague warning sign gets one extra honest sentence. It is
    # added after the fixed safety text, never in place of it.
    note = ""
    if safety.get("needs_clarification"):
        note = CLARIFY_NOTE if safety.get("negated") else AMBIGUOUS_NOTE
        reply += f"\n\n{note}"

    return {
        "reply": reply,
        "safety": safety,
        "topic": topic["label"],
        "profile": profile,
        "style_name": STYLE_NAMES[profile],
        "safety_applied": safety["severity"] != "routine",
        "style_suppressed": False,
        "numbers": numbers or {},
        "sections": {
            "safety": safety["message"],
            "facts": facts,
            "style": style_text,
            "next_step": next_step,
            "note": note,
        },
        "sources": [
            "Fixed safety rule set (ai_engine/safety/safety_rules.py)",
            "General public health guidance (NHS, CDC): non-diagnostic summary",
        ],
        "llm_used": used_llm,
    }
