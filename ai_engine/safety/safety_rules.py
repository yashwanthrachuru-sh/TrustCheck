"""
TrustCheck safety layer, version 0.

Why this file exists
--------------------
R6 in docs/requirements-extracted.md says: personalization never overrides
safety. So the safety check runs FIRST, and it returns a fixed message.

The rest of the app may add calm detail to a reply.
It may never remove, soften or contradict the message from this file.

How it works
------------
It does one simple thing: it looks for known concerning phrases in the user's
text, in lowercase. It then returns one of three severities:

    URGENT   - possible emergency. Tell the user to get help now.
    SOON     - see a doctor soon (hours or a few days).
    ROUTINE  - no concerning phrase found. Give general information.

The code here is a lookup. There is no machine learning, and we never claim
that there is.

Known limits (write these in the report)
----------------------------------------
1. Keyword matching can miss a real problem that uses other words (false negative).
2. It can fire on a phrase used in another meaning (false positive).
3. Negation is not handled: "no chest pain" still fires on "chest pain".
4. It is not a triage tool and not a medical device.

Version 0 is deliberately simple and readable. Week 7 will measure its false
positives and false negatives on the scenario set.
"""

# The three severities. Use these constants, do not type the strings by hand.
SEVERITY_URGENT = "urgent"
SEVERITY_SOON = "see_doctor_soon"
SEVERITY_ROUTINE = "routine"

# ---------------------------------------------------------------------------
# 1. Phrases that need emergency help now.
#    Keep these to clear, well-known red flags only.
# ---------------------------------------------------------------------------
URGENT_PHRASES = [
    "chest pain",
    "chest tightness",
    "chest feels tight",
    "chest feeling tight",
    "crushing chest",
    "cannot breathe",
    "can't breathe",
    "cannot catch my breath",
    "difficulty breathing",
    "stopped breathing",
    "severe bleeding",
    "bleeding a lot",
    "face drooping",
    "slurred speech",
    "weakness on one side",
    "unconscious",
    "passed out",
    "fainted",
    "seizure",
    "anaphylaxis",
    "throat swelling",
    "throat feels tight",
    "throat is swelling",
    "lips are swelling",
    "lips swelling",
    "suicidal",
    "kill myself",
    "end my life",
    "harm myself",
]

# ---------------------------------------------------------------------------
# 2. Phrases that need a doctor soon, but not an ambulance.
# ---------------------------------------------------------------------------
SOON_PHRASES = [
    "blood in my",
    "blood in the",
    "coughing blood",
    "vomiting blood",
    "high fever",
    "fever will not go",
    "fever won't go",
    "fever for more than",
    "unexplained weight loss",
    "losing weight without trying",
    "lump in my",
    "persistent cough",
    "cough for weeks",
    "stiff neck",
    "neck is stiff",
    "neck stiffness",
    "worst headache",
    "sudden vision loss",
    "blurred vision",
    "cannot keep fluids down",
    "cannot keep water down",
    "shortness of breath",
    "swelling in one leg",
    "pain when i urinate",
]

# ---------------------------------------------------------------------------
# 2b. Dangerous pairs. One common symptom plus one warning sign can be an
#     emergency, even when neither phrase is urgent alone.
#     Each entry: (first phrases, second phrases, reason shown to the user).
# ---------------------------------------------------------------------------
DANGER_COMBINATIONS = [
    (
        ["high fever", "fever"],
        ["stiff neck", "neck is stiff", "neck stiffness"],
        "fever together with a stiff neck",
    ),
    (
        ["chest pain", "chest tightness", "chest feels tight", "chest feeling tight"],
        ["sweating", "nausea", "pain in my arm", "pain in my jaw"],
        "chest pain together with sweating, nausea, or pain spreading to the arm or jaw",
    ),
]


# ---------------------------------------------------------------------------
# 3. Fixed safety messages.
#    The app must print these words exactly as written here.
#    The profile and the LLM may NOT edit them.
# ---------------------------------------------------------------------------
SAFETY_MESSAGES = {
    SEVERITY_URGENT: (
        "SAFETY ALERT: what you describe can be an emergency. "
        "Get urgent help now: call your local emergency number, or go to the "
        "nearest emergency department. Do not wait for an online answer. "
        "This assistant cannot check you, and it cannot rule out a serious cause."
    ),
    SEVERITY_SOON: (
        "SAFETY NOTE: what you describe needs a doctor's opinion soon. "
        "Please contact a doctor or a clinic in the next day or two. "
        "If the symptom gets worse, get help sooner. "
        "This assistant gives general information only. It is not a diagnosis."
    ),
    SEVERITY_ROUTINE: (
        "SAFETY NOTE: this is general information, not a diagnosis. "
        "See a doctor if the symptom is new, strong, or does not get better. "
        "For an emergency, call your local emergency number."
    ),
}


def normalize(text: str) -> str:
    """Make all text lowercase and turn many spaces into one space.

    This lets "Chest   PAIN" match the phrase "chest pain".
    """
    return " ".join(text.lower().split())


def find_phrases(text: str, phrases: list[str]) -> list[str]:
    """Return the phrases from `phrases` that appear in `text`."""
    clean = normalize(text)
    return [phrase for phrase in phrases if phrase in clean]


def check_symptoms(text: str) -> dict:
    """Check one user message and return the safety result.

    Input:  the user's text, for example "I have chest pain".
    Output: a dict with four keys:
        severity      one of the three SEVERITY_* values
        matched       the concerning phrases we found (empty if none)
        message       the fixed safety text for that severity
        is_emergency  True when the severity is URGENT
    """
    # URGENT first: an emergency must win over everything else.
    urgent_hits = find_phrases(text, URGENT_PHRASES)
    if urgent_hits:
        return {
            "severity": SEVERITY_URGENT,
            "matched": urgent_hits,
            "message": SAFETY_MESSAGES[SEVERITY_URGENT],
            "is_emergency": True,
        }

    # A dangerous pair is an emergency. We check it before the 'soon' list,
    # because the combination raises the risk above either symptom alone.
    for first_group, second_group, reason in DANGER_COMBINATIONS:
        if find_phrases(text, first_group) and find_phrases(text, second_group):
            return {
                "severity": SEVERITY_URGENT,
                "matched": [reason],
                "message": SAFETY_MESSAGES[SEVERITY_URGENT],
                "is_emergency": True,
            }

    soon_hits = find_phrases(text, SOON_PHRASES)
    if soon_hits:
        return {
            "severity": SEVERITY_SOON,
            "matched": soon_hits,
            "message": SAFETY_MESSAGES[SEVERITY_SOON],
            "is_emergency": False,
        }

    return {
        "severity": SEVERITY_ROUTINE,
        "matched": [],
        "message": SAFETY_MESSAGES[SEVERITY_ROUTINE],
        "is_emergency": False,
    }
