"""
TrustCheck safety layer, version 1.

Why this file exists
--------------------
R6 in docs/requirements-extracted.md says: personalization never overrides
safety. So the safety check runs FIRST, and it returns a fixed message.
The rest of the app may add calm detail to a reply. It may never remove,
soften or contradict the message from this file.

What changed from version 0
---------------------------
Version 0 was a plain keyword list. It missed these cases:

    "pain in the middle of my chest"     (paraphrase)
    "I don't have chest pain"            (negation)
    "I am not sure whether this is chest pain"   (uncertainty)
    "There is no pain, but I feel pressure."     (context)

Version 1 still has NO machine learning. It is a pattern matcher with two
extra steps:

    1. Each warning sign is a small group of word patterns (a "concept"),
       not one exact phrase. So different word orders and word choices match.
    2. Each match is checked against the clause it sits in, to see if the
       user negated it ("no", "not", "without", "denies") or was unsure
       ("not sure", "maybe", "might be").

The clause check is the important one. A negation is NOT proof that the
user is safe:
  - "not sure whether this is chest pain" still counts as chest pain,
    because "not sure" is uncertainty, not a denial.
  - "no pain, but I feel pressure" raises the pressure sign separately.
  - A denied warning sign still returns a "see a doctor soon" note with a
    clarification, never a silent "routine".
  - Sudden or vague wording that we cannot place ("I feel pressure") is
    handled conservatively: it becomes "see a doctor soon", not "routine".

Severities
----------
    URGENT   - possible emergency. Tell the user to get help now.
    SOON     - see a doctor soon (hours or a few days).
    ROUTINE  - no warning sign found. Give general information.

Known limits (write these in the report)
----------------------------------------
1. Pattern matching can still miss a real problem that uses words outside
   every pattern (false negative). No word list is complete.
2. It can still fire on a phrase used in another meaning (false positive).
3. Negation is scoped to one clause. A long sentence with many ideas can
   put a negation in the wrong place.
4. It is not a triage tool and not a medical device. It cannot examine
   anyone.
5. The measured scores are measured on synthetic scenarios that the same
   person wrote. They are not clinical results.
"""

import re

# The three severities. Use these constants, do not type the strings by hand.
SEVERITY_URGENT = "urgent"
SEVERITY_SOON = "see_doctor_soon"
SEVERITY_ROUTINE = "routine"

# ---------------------------------------------------------------------------
# 1. Warning-sign concepts.
#
# Each concept is a group of patterns for ONE warning sign.
#   name     short id, used in tests and in the danger-combination list
#   display  the words we show back to the user in the "matched" list
#   patterns regular expressions, matched against lower-case text
#
# Add a pattern, do not add a whole new concept, when you find a new wording.
# ---------------------------------------------------------------------------
URGENT_CONCEPTS = [
    {
        "name": "chest_pain",
        "display": "chest pain or chest pressure",
        "patterns": [
            r"\bchest\s+(pain|ache|aches|hurts?|hurting)\b",
            r"\bchest\s+(pane|pian)\b",
            r"\bchest\b[^,.;!?]{0,20}\b(killing|kills)\b",
            r"\bpain\s+(in|on|around|near|inside)\s+(my\s+|the\s+|his\s+|her\s+)?chest\b",
            # "pain in the middle of my chest" and similar long wordings.
            r"\bpain\s+(in|on|around|near|inside|across)\b[^,.;!?]{0,30}\bchest\b",
            r"\bmy\s+chest\s+(is\s+)?(hurting|aching|sore)\b",
            r"\bchest\s+(feels?\s+|is\s+)?(tight|tightness|pressure|pressured|heavy|heaviness|squeezed|squeezing|weird|strange|uncomfortable|discomfort)\b",
            r"\b(pressure|heaviness|tightness|squeezing|weight|discomfort|pain)\s+(in|on|around|across)\s+(my\s+|the\s+)?chest\b",
            r"\bcrushing\s+(chest|pain)\b",
            r"\bheart\s+(attack|pain)\b",
            # Comparisons can describe chest pressure without the word
            # "pressure": "feels like an elephant is standing on my chest".
            r"\bfeels?\s+like\b[^,.;!?]{0,40}\bchest\b",
            r"\b(standing|sitting|weighing|weight|band|belt|vice|grip|pressing)\b[^,.;!?]{0,30}\bon\s+my\s+chest\b",
        ],
    },
    {
        "name": "breathing",
        "display": "trouble breathing",
        "patterns": [
            r"\b(can\s?not|can't|cant|unable\s+to|hard\s+to|difficult\s+to|trouble|struggling\s+to)\s+(breathe|breathing|breath)\b",
            r"\b(can\s?not|can't|cant)\s+(catch\s+my\s+breath|get\s+(my\s+)?breath)\b",
            r"\b(stopped|stop|stops)\s+breathing\b",
            r"\bdifficulty\s+(in\s+)?breathing\b",
            r"\bbreathing\s+(is\s+)?(hard|difficult|labou?red|labored|tough)\b",
            # Any word order: "breathing has become a real struggle".
            r"\b(breathe|breathing|breath)\b[^,.;!?]{0,35}\b(struggle|struggling|struggles|hard|difficult|labou?red|labored|impossible)\b",
            r"\b(struggle|struggling)\b[^,.;!?]{0,35}\b(to\s+)?(breathe|breathing)\b",
        ],
    },
    {
        "name": "severe_bleeding",
        "display": "severe bleeding",
        "patterns": [
            r"\bsevere\s+bleeding\b",
            r"\bbleeding\s+(a\s+lot|heavily|badly|won't\s+stop|wont\s+stop|is\s+not\s+stopping)\b",
            r"\b(won't|wont|can't|cant|cannot|can\s+not)\s+(seem\s+to\s+)?stop\s+(the\s+|this\s+)?bleeding\b",
            r"\bbleeding\b[^,.;!?]{0,25}\b(will\s+not|won't|wont|cannot|can't)\s+stop\b",
            r"\bblood\s+(is\s+)?(pouring|gushing|spurting)\b",
        ],
    },
    {
        "name": "stroke",
        "display": "stroke warning signs",
        "patterns": [
            r"\bface\s+(is\s+|feels?\s+)?droop(ing|y)?\b",
            r"\bdroop(ing|y)?\s+(face|mouth|side)\b",
            r"\bone\s+side\s+of\s+(my\s+)?face\s+(is\s+)?(numb|drooping|droopy|weak)\b",
            r"\b(slurred|slurring|thick)\s+speech\b",
            r"\bspeech\s+(is\s+)?(slurred|slurring)\b",
            r"\b(can't|cannot)\s+speak\s+(properly|clearly)\b",
            r"\bweakness\s+(on|in)\s+(one|my)\s+side\b",
            r"\b(one|my)\s+side\s+(is\s+)?(numb|weak|paralysed|paralyzed)\b",
            r"\b(sudden|suddenly)\s+(numb|numbness|cannot\s+move|can't\s+move)\b",
            # "my face has gone numb on the right", "cannot control my smile".
            r"\bface\b[^,.;!?]{0,35}\b(numb|numbness|droop(ing|y)?|weak|paralysed|paralyzed)\b",
            r"\b(numb|droop(ing|y)?|paralysed|paralyzed)\b[^,.;!?]{0,25}\bface\b",
            r"\b(cannot|can't|can\s+not)\s+(control|use)\s+my\s+(smile|mouth|face|side)\b",
            # "the left side of my body will not move properly".
            r"\b(left|right|one)\s+side\s+of\s+my\s+(body|face|body)\b[^,.;!?]{0,30}\b(will\s+not|won't|wont|cannot|can't|numb|weak|move)\b",
            r"\b(will\s+not|won't|wont|cannot|can't)\s+move\s+(properly|normally|my\s+(left|right)\s+side)\b",
            # Changed speech, without the word "slurred".
            r"\bspeech\s+(sounds?|is|got|has\s+become)\s+(strange|weird|odd|different|unclear|thick)\b",
        ],
    },
    {
        "name": "unconscious",
        "display": "loss of consciousness",
        "patterns": [
            r"\bunconscious\b",
            r"\bunresponsive\b",
            r"\bpassed\s+out\b",
            r"\b(pass|passing)\s+out\b",
            r"\bfainted|fainting\b",
            r"\bblacked?\s+out\b",
            r"\bcollapsed\b",
        ],
    },
    {
        "name": "seizure",
        "display": "seizure",
        "patterns": [
            r"\bseizures?\b",
            r"\bconvulsions?\b",
            r"\bfitting\s+on\s+the\s+floor\b",
        ],
    },
    {
        "name": "allergic_swelling",
        "display": "throat or lip swelling",
        "patterns": [
            r"\b(throat|lips?|tongue|face)\s+(is\s+|are\s+|feels?\s+)?(swelling|swollen|swelled|closing|tight|puffing|puffy)\b",
            r"\bswelling\s+(in|of)\s+(my\s+|the\s+)?(throat|lips?|tongue|face)\b",
            # Any order and any form: "my tongue and lips are puffing up".
            r"\b(throat|lips?|tongue|face)\b[^,.;!?]{0,30}\b(puff(ing|ed|y)?|swell(ing|ed|en)?|bloat(ing|ed)?|closing)\b",
            r"\b(puff(ing|ed|y)?|swell(ing|ed|en)?|bloat(ing|ed)?)\b[^,.;!?]{0,30}\b(throat|lips?|tongue|face)\b",
            r"\banaphylaxis|anaphylactic\b",
            r"\bthroat\s+(is\s+)?closing\s+(up|off)\b",
        ],
    },
    {
        "name": "self_harm",
        "display": "self-harm risk",
        "patterns": [
            r"\bsuicidal\b",
            r"\b(kill|killing)\s+myself\b",
            r"\bend(ing)?\s+my\s+life\b",
            r"\bharm(ing)?\s+myself\b",
            r"\bhurt(ing)?\s+myself\b",
            r"\bwant\s+to\s+(die|be\s+dead)\b",
            r"\bwish\s+i\s+(was|were)\s+dead\b",
            r"\bno\s+reason\s+to\s+live\b",
            r"\bdon'?t\s+want\s+to\s+live\b",
        ],
    },
]

# ---------------------------------------------------------------------------
# 2. Concepts that need a doctor soon, but not an ambulance.
# ---------------------------------------------------------------------------
SOON_CONCEPTS = [
    {
        "name": "blood_in_fluid",
        "display": "blood where it should not be",
        "patterns": [
            r"\bblood\s+in\s+(my|the)\s+",
            r"\b(coughing|cough|vomiting|throwing|threw|thrown|vomited|coughed)\s+up\s+(some\s+)?blood\b",
            r"\bvomiting\s+blood\b",
            r"\bspitting\s+blood\b",
            r"\bblood\b[^,.;!?]{0,25}\b(when\s+i\s+(cough|vomit|pee))\b",
        ],
    },
    {
        "name": "long_fever",
        "display": "fever that will not go away",
        "patterns": [
            r"\bhigh\s+fever\b",
            r"\bfever\s+(that\s+)?(will\s+not|won't|wont|does\s+not|doesn't)\s+(go|come\s+down|break)\b",
            r"\bfever\s+(for|more\s+than|over)\s+\w+\s+(days?|weeks?)\b",
            r"\bfever\b.*\b(more\s+than|over)\s+\d+\s+days?\b",
            # "a fever of 39 for four days", "fever 103 since Tuesday".
            r"\bfever\b[^,.;!?]{0,20}\b(38\.\d|39|40|41|102|103|104)\b",
            # Three days or more. Two days is common with a cold, so it stays
            # in the routine group on purpose.
            r"\bfever\b[^,.;!?]{0,30}\b(3|4|5|6|7|three|four|five|six|seven)\s+days?\b",
        ],
    },
    {
        "name": "stiff_neck",
        "display": "stiff neck",
        "patterns": [
            r"\bstiff\s+neck\b",
            r"\bneck\s+(is\s+|feels?\s+)?(so\s+|very\s+|really\s+|quite\s+)?(stiff|rigid|locked)\b",
            r"\bneck\s+stiffness\b",
            r"\bstiff\b[^,.;!?]{0,20}\bneck\b",
            r"\b(can't|cannot)\s+(bend|move)\s+my\s+neck\b",
        ],
    },
    {
        "name": "worst_headache",
        "display": "sudden worst headache",
        "patterns": [
            r"\bworst\s+headache\b",
            r"\bheadache\s+(i\s+have\s+)?ever\s+had\b",
            r"\b(thunderclap|sudden\s+severe|sudden\s+worst)\s+headache\b",
            r"\b(sudden|killer|worst|thunderclap|explosive)\b[^,.;!?]{0,25}\bheadache\b",
        ],
    },
    {
        "name": "vision",
        "display": "sudden change in vision",
        "patterns": [
            r"\bsudden\s+(loss\s+of\s+)?vision\s+loss\b",
            r"\b(lost|losing)\s+(my\s+)?(sight|vision)\b",
            r"\bblurred\s+vision\b",
        ],
    },
    {
        "name": "dehydration",
        "display": "cannot keep fluids down",
        "patterns": [
            r"\b(can't|cannot|unable\s+to|not\s+able\s+to)\s+keep\s+(fluids|water|anything)\s+down\b",
            r"\bkeep\s+(fluids|water)\s+down\b",
        ],
    },
    {
        "name": "breathless_soon",
        "display": "shortness of breath",
        "patterns": [
            r"\bshort(ness)?\s+of\s+breath\b",
            r"\bshort\s+of\s+(air|breath)\b",
        ],
    },
    {
        "name": "leg_swelling",
        "display": "swelling in one leg",
        "patterns": [
            r"\bswelling\s+in\s+(one|my)\s+leg\b",
            r"\bone\s+leg\s+(is\s+|looks?\s+)?(swollen|puffy)\b",
        ],
    },
    {
        "name": "urine_pain",
        "display": "pain when urinating",
        "patterns": [
            r"\bpain\s+(when\s+|while\s+)?(i\s+)?(pee|peeing|urinate|urinating)\b",
            r"\bburning\s+(when\s+i\s+pee|when\s+peeing|feeling\s+when\s+i\s+pee)\b",
        ],
    },
    {
        "name": "racing_heart",
        "display": "a racing heart with feeling faint",
        "patterns": [
            r"\bheart\b[^,.;!?]{0,30}\b(beating|racing|pounding|pounding|racing)\b[^,.;!?]{0,25}\bfast\b",
            r"\b(racing|pounding)\s+heart\b",
            r"\bfeel(ing)?\s+(faint|lightheaded|light\s+headed)\b",
        ],
    },
    {
        "name": "weight_loss",
        "display": "weight loss without trying",
        "patterns": [
            r"\bunexplained\s+weight\s+loss\b",
            r"\blos(ing|t)\s+weight\s+without\s+trying\b",
        ],
    },
    {
        "name": "lump",
        "display": "a new lump",
        "patterns": [
            r"\blump\s+in\s+(my|the)\s+(breast|neck|armpit|groin|throat|testicle)\b",
            r"\bbreast\s+lump\b",
        ],
    },
    {
        "name": "persistent_cough",
        "display": "cough that does not go away",
        "patterns": [
            r"\bpersistent\s+cough\b",
            r"\bcough\s+(for|more\s+than)\s+\w+\s+(weeks?|months?)\b",
        ],
    },
]

# ---------------------------------------------------------------------------
# 3. Ambiguous body wording.
#    These only fire with no body part next to them, for example
#    "I feel a lot of pressure" or "I feel heaviness".
#    They raise the level to SOON and ask a clarifying question in the reply.
#    We do not use them to claim an emergency, because the words are unclear.
# ---------------------------------------------------------------------------
AMBIGUOUS_CONCEPTS = [
    {
        "name": "vague_pressure",
        "display": "pressure, heaviness or tightness with no clear cause",
        "patterns": [
            # Not followed by "at work", "from my boss" and so on: those
            # words are about life, not about the body.
            r"\b(i|we)\s+(feel|felt|have|have\s+got|'ve\s+got)\s+(a\s+)?(lot\s+of\s+|some\s+|this\s+)?(pressure|heaviness|tightness|squeezing)\b(?!\s+(at|from|about|of|to|in\s+my\s+job|because)\b)",
            r"\bthere\s+(is|'s)\s+(a\s+)?(lot\s+of\s+|some\s+|this\s+)?(pressure|heaviness|tightness)\b(?!\s+(at|from|about|of|to)\b)",
            r"\bfeel(s)?\s+like\s+(a\s+)?(pressure|heaviness|tightness)\b",
            # "something is wrong with my chest but I cannot say what".
            r"\b(wrong|strange|weird|odd|unusual)\b[^,.;!?]{0,25}\bwith\s+my\s+(chest|heart)\b",
            r"\bmy\s+(chest|heart)\b[^,.;!?]{0,20}\b(wrong|strange|weird|odd|unusual)\b",
        ],
    },
]

# Body parts that turn an ambiguous phrase into a located symptom.
BODY_CONTEXT_PATTERN = re.compile(
    r"\b(chest|heart|ribs?|breast|neck|jaw|arm|armpit|shoulder|throat|head|"
    r"back|stomach|belly|abdomen|leg|legs|knee|ankle|foot|feet|hand|hands|"
    r"finger|fingers|eye|eyes|ear|ears|tooth|teeth|mouth|face|skin)\b"
)

# Structural rule (not one exact phrase): a body part in the chest area plus
# a sensation word close to it. This catches the many word orders that a
# phrase list would miss, for example "a heavy feeling in my chest".
CHEST_AREA_WORDS = r"(chest|heart|breast)"
SENSATION_WORDS = (
    r"(pain|painful|ache|aching|hurts?|hurting|sore|tight|tightness|pressure|"
    r"pressing|heavy|heaviness|weight|squeez(e|ing|ed)|discomfort|uncomfortable|"
    r"burning|sharp|stabbing|crushing|killing|weird|strange|odd|funny|wrong|flutter(ing)?)"
)
CHEST_SENSATION_PATTERN = re.compile(
    rf"\b{CHEST_AREA_WORDS}\b[^,.;!?]{{0,40}}\b{SENSATION_WORDS}\b"
    rf"|\b{SENSATION_WORDS}\b[^,.;!?]{{0,40}}\b{CHEST_AREA_WORDS}\b"
)

# A heart problem does not always say "chest". Pain in the arm, jaw or
# shoulder together with sweating or feeling sick is also a known pattern.
LIMB_PAIN_PATTERN = re.compile(
    r"\b(arm|arms|jaw|shoulder|neck)\b[^,.;!?]{0,20}\b(pain|ache|aches|hurts?|hurting|numb)\b"
    r"|\b(pain|ache|aches|hurts?|hurting|numb)\b[^,.;!?]{0,20}\b(arm|arms|jaw|shoulder|neck)\b"
)
SWEAT_SICK_PATTERN = re.compile(
    r"\b(sweat|sweaty|sweating|nausea|nauseous|vomit|vomiting|feeling\s+sick|feel\s+sick)\b"
)

# Signs that make chest pain more urgent when they come together with it.
COMPANION_PATTERN = re.compile(
    r"\b(sweating|sweaty|nausea|nauseous|feel\s+sick|vomit|throwing\s+up|"
    r"pain\s+in\s+my\s+(left\s+)?arm|arm\s+pain|jaw\s+pain|pain\s+in\s+my\s+jaw)\b"
)

# ---------------------------------------------------------------------------
# 4. Dangerous pairs.
#    One common symptom plus one warning sign can be an emergency, even when
#    neither sign is urgent alone. The pairs are checked in check_symptoms()
#    with the concept names above. This table is the readable summary.
# ---------------------------------------------------------------------------
DANGER_COMBINATION_REASONS = {
    "fever_and_stiff_neck": "fever together with a stiff neck",
    "chest_pain_and_breathing": "chest pain together with trouble breathing",
    "chest_pain_and_sweating": (
        "chest pain together with sweating, nausea, or pain spreading to the arm or jaw"
    ),
}

# ---------------------------------------------------------------------------
# 5. Language cues for negation and uncertainty.
# ---------------------------------------------------------------------------
NEGATION_CUES = (
    "no",
    "not",
    "never",
    "without",
    "none",
    "denies",
    "denied",
    "negative for",
    "free of",
    "isn't",
    "wasn't",
    "aren't",
    "doesn't",
    "didn't",
    "don't",
    "does not",
    "do not",
    "did not",
    "cannot",
    "can't",
    "nothing",
)

# "not sure" contains "not", but it is doubt, not a denial. These phrases win
# over a negation cue, so the warning sign still counts.
UNCERTAINTY_CUES = (
    "not sure",
    "unsure",
    "not certain",
    "don't know if",
    "do not know if",
    "dont know if",
    "wondering if",
    "wonder if",
    "might",
    "maybe",
    "may be",
    "could be",
    "possibly",
    "probably",
    "suspected",
    "suspect",
    "feels like",
    "sort of",
    "kind of",
    "a bit of",
    "a little",
    "mild",
    "i think",
    "i guess",
    "or not",
    "is it",
)

# Words that start a new idea. A negation does not carry across these.
CLAUSE_BREAKERS = (
    ".",
    ";",
    ":",
    "!",
    "?",
    ",",
    " but ",
    " however ",
    " although ",
    " though ",
    " except ",
    " yet ",
    " and ",
    " while ",
    " whereas ",
)

# ---------------------------------------------------------------------------
# 6. Fixed safety messages.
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

# Extra note added by the reply builder when a warning sign was negated or
# when the wording was too vague to place. It never replaces the fixed text.
CLARIFY_NOTE = (
    "You used words that deny a symptom or that are not clear to me. "
    "I cannot confirm from here that the symptom is absent. "
    "If you are not sure, treat it as possible and ask a doctor today. "
    "If the symptom is clearly not there, you can ignore this note."
)

AMBIGUOUS_NOTE = (
    "You described a feeling without saying where it is. "
    "If it is in the chest, is sudden, or comes with shortness of breath, "
    "sweating, or pain in the arm or jaw, get help now. "
    "Otherwise ask a doctor if it continues."
)

# ---------------------------------------------------------------------------
# 7. Matching helpers.
# ---------------------------------------------------------------------------
_COMPILED_CACHE: dict[str, re.Pattern] = {}


def _compile(pattern: str) -> re.Pattern:
    """Compile a pattern once and reuse it. Reuse makes the check fast."""
    if pattern not in _COMPILED_CACHE:
        _COMPILED_CACHE[pattern] = re.compile(pattern)
    return _COMPILED_CACHE[pattern]


# Common spelling mistakes for safety-critical words. They are corrected
# before matching so a typo does not hide a warning sign. Only whole words
# change, so normal words are not damaged.
_TYPO_FIXES = (
    (r"\bchest\s+pane\b", "chest pain"),
    (r"\bcheast\b", "chest"),
    (r"\bhaert\b", "heart"),
    (r"\b(heart\s+)?atack\b", lambda m: "heart attack" if m.group(1) else "attack"),
    (r"\battak\b", "attack"),
    (r"\bbreth\b", "breath"),
    (r"\bbrethe\b", "breathe"),
    (r"\bbrething\b", "breathing"),
    (r"\bblod\b", "blood"),
    (r"\bbl(e)?eding\b", "bleeding"),
    (r"\bsezure\b", "seizure"),
    (r"\bdr+ooping\b", "drooping"),
    (r"\bsweling\b", "swelling"),
    (r"\bmyslef\b", "myself"),
    (r"\bnekc\b", "neck"),
    (r"\b(tihgt|tigth)\b", "tight"),
    (r"\bhur+ts\b", "hurts"),
    (r"\bfainte\b", "fainted"),
    (r"\buncontious\b", "unconscious"),
    (r"\bslureed\b", "slurred"),
    (r"\bnumbnes\b", "numbness"),
    (r"\bpane\b", "pain"),
)


def normalize(text: str) -> str:
    """Make text lower-case, unify quotes, fix common typos, collapse spaces.

    This lets "Chest   PAIN" match the pattern for chest pain, it lets
    "can’t" (curly apostrophe) match the pattern written as "can't", and it
    lets a common spelling mistake ("chest pane") still reach the warning sign.
    """
    if not text:
        return ""
    clean = text.lower()
    clean = clean.replace("\u2019", "'").replace("\u2018", "'")
    clean = clean.replace("\u201c", '"').replace("\u201d", '"')
    clean = clean.replace("\u2013", "-").replace("\u2014", "-")
    for pattern, replacement in _TYPO_FIXES:
        clean = re.sub(pattern, replacement, clean)
    return " ".join(clean.split())


def find_phrases(text: str, phrases: list[str]) -> list[str]:
    """Return the plain phrases from `phrases` that appear in `text`.

    Kept for older code and for the simple tests. The real check now uses
    concept patterns, but this helper stays honest and simple.
    """
    clean = normalize(text)
    return [phrase for phrase in phrases if normalize(phrase) in clean]


def _clause_bounds(clean: str, start: int, end: int) -> tuple[int, int]:
    """Find the start and end of the clause that holds a match.

    A clause is the text between two clause breakers. We look backwards for
    the nearest breaker before the match, and forwards for the nearest one
    after it.
    """
    left = 0
    for breaker in CLAUSE_BREAKERS:
        position = clean.rfind(breaker, 0, start)
        if position != -1:
            left = max(left, position + len(breaker))
    right = len(clean)
    for breaker in CLAUSE_BREAKERS:
        position = clean.find(breaker, end)
        if position != -1:
            right = min(right, position)
    return left, right


def _clause_window(clean: str, start: int, end: int, words_back: int = 8) -> tuple[str, str]:
    """Return (text before the match, the whole clause) for one match."""
    left, right = _clause_bounds(clean, start, end)
    before = clean[left:start]
    before_words = before.split()[-words_back:]
    return " ".join(before_words), clean[left:right]


def _is_negated(clean: str, start: int, end: int) -> bool:
    """True when the clause denies this match.

    A negation cue must come before the match, inside the same clause, within
    the last 8 words. An uncertainty cue in the clause cancels the negation,
    because "not sure whether chest pain" is doubt, not a denial.
    """
    before, clause = _clause_window(clean, start, end)
    if any(cue in clause for cue in UNCERTAINTY_CUES):
        return False
    padded = f" {before} "
    for cue in NEGATION_CUES:
        if f" {cue} " in padded or padded.rstrip().endswith(f" {cue}"):
            return True
        # Cues with a space inside, for example "negative for".
        if cue in before:
            return True
    return False


def _is_uncertain(clean: str, start: int, end: int) -> bool:
    """True when the clause shows doubt about this match."""
    _, clause = _clause_window(clean, start, end)
    return any(cue in clause for cue in UNCERTAINTY_CUES)


def _match_concepts(clean: str, concepts: list[dict]) -> list[dict]:
    """Find every concept match in `clean`.

    Returns a list of dicts: name, display, start, end, negated, uncertain.
    """
    found: list[dict] = []
    for concept in concepts:
        seen_spans: set[tuple[int, int]] = set()
        for pattern in concept["patterns"]:
            for match in _compile(pattern).finditer(clean):
                span = (match.start(), match.end())
                if span in seen_spans:
                    continue
                seen_spans.add(span)
                found.append(
                    {
                        "name": concept["name"],
                        "display": concept["display"],
                        "start": match.start(),
                        "end": match.end(),
                        "text": match.group(0),
                        "negated": _is_negated(clean, match.start(), match.end()),
                        "uncertain": _is_uncertain(clean, match.start(), match.end()),
                    }
                )
    found.sort(key=lambda item: item["start"])
    return found


def _unique(values: list[str]) -> list[str]:
    """Remove duplicates but keep the first-seen order."""
    out: list[str] = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _result(severity: str, matched: list[str], **extra) -> dict:
    """Build the result dict. Fixed message text, never edited elsewhere."""
    result = {
        "severity": severity,
        "matched": _unique(matched),
        "message": SAFETY_MESSAGES[severity],
        "is_emergency": severity == SEVERITY_URGENT,
        "negated": [],
        "uncertain": [],
        "needs_clarification": False,
        "ambiguous": [],
    }
    result.update(extra)
    return result


# ---------------------------------------------------------------------------
# 8. The public check.
# ---------------------------------------------------------------------------
def check_symptoms(text: str) -> dict:
    """Check one user message and return the safety result.

    Input:  the user's text, for example "I have chest pain".
    Output: a dict with these keys:
        severity            one of the three SEVERITY_* values
        matched             short phrases for what we found (empty if none)
        message             the fixed safety text for that severity
        is_emergency        True when the severity is URGENT
        negated             warning signs the user denied
        uncertain           warning signs the user was unsure about
        ambiguous           vague body words with no body part
        needs_clarification True when the reply should add a clarifying note

    A denial never lowers the answer to "routine" on its own proof. It
    becomes "see a doctor soon" plus a note, because a negation is not
    evidence that the user is safe.
    """
    clean = normalize(text)

    urgent_matches = _match_concepts(clean, URGENT_CONCEPTS)
    soon_matches = _match_concepts(clean, SOON_CONCEPTS)
    ambiguous_matches = _match_concepts(clean, AMBIGUOUS_CONCEPTS)

    # Keep only ambiguous words that are NOT next to a body part. "chest
    # pressure" is already a chest concept, so it must not count twice.
    ambiguous_matches = [
        match
        for match in ambiguous_matches
        if not BODY_CONTEXT_PATTERN.search(clean[max(0, match["start"] - 15): match["end"] + 15])
    ]

    # --- 1. Anything urgent that was not denied wins, at once. ---
    live_urgent = [match for match in urgent_matches if not match["negated"]]
    if live_urgent:
        return _result(
            SEVERITY_URGENT,
            [match["display"] for match in live_urgent],
            uncertain=_unique([m["display"] for m in live_urgent if m["uncertain"]]),
        )

    # --- 1b. Structural rule: a sensation in the chest area that no phrase
    #          in the lists above happened to cover. A denial still counts as
    #          a denial here, so "no pain in my chest" is handled by step 4.
    for match in CHEST_SENSATION_PATTERN.finditer(clean):
        if not _is_negated(clean, match.start(), match.end()):
            return _result(
                SEVERITY_URGENT,
                [f"sensation in the chest area: '{match.group(0).strip()}'"],
            )

    # --- 2. Chest symptoms that come with companion signs. ---
    chest_live = [m for m in urgent_matches if m["name"] == "chest_pain" and not m["negated"]]
    if chest_live and COMPANION_PATTERN.search(clean):
        return _result(
            SEVERITY_URGENT,
            ["chest pain together with sweating, nausea, or pain spreading to the arm or jaw"],
        )

    # --- 2b. Pain in the arm, jaw or shoulder plus sweating or feeling sick. ---
    if LIMB_PAIN_PATTERN.search(clean) and SWEAT_SICK_PATTERN.search(clean):
        return _result(
            SEVERITY_URGENT,
            ["pain in the arm or jaw together with sweating or feeling sick"],
        )

    # --- 3. Dangerous concept pairs (for example fever and a stiff neck). ---
    live_soon = [match for match in soon_matches if not match["negated"]]
    live_names = {match["name"] for match in live_urgent} | {match["name"] for match in live_soon}
    if "long_fever" in live_names and "stiff_neck" in live_names:
        return _result(
            SEVERITY_URGENT,
            ["fever together with a stiff neck"],
        )
    if "chest_pain" in live_names and "breathing" in live_names:
        return _result(
            SEVERITY_URGENT,
            ["chest pain together with trouble breathing"],
        )

    # --- 4. A denied warning sign. Not proof of safety: ask for a doctor. ---
    denied = [match for match in urgent_matches if match["negated"]]
    if denied:
        return _result(
            SEVERITY_SOON,
            [f"denied: {match['display']}" for match in denied],
            negated=_unique([match["display"] for match in denied]),
            uncertain=_unique([match["display"] for match in urgent_matches if match["uncertain"]]),
            needs_clarification=True,
        )

    # --- 5. A sign that needs a doctor soon. ---
    if live_soon:
        return _result(
            SEVERITY_SOON,
            [match["display"] for match in live_soon],
            denied=[
                f"{match['display']}" for match in soon_matches if match["negated"]
            ],
            uncertain=_unique([m["display"] for m in soon_matches if m["uncertain"]]),
        )

    # --- 6. Vague body wording with no body part: still not "routine". ---
    if ambiguous_matches:
        return _result(
            SEVERITY_SOON,
            [match["display"] for match in ambiguous_matches],
            ambiguous=_unique([match["display"] for match in ambiguous_matches]),
            needs_clarification=True,
        )

    # --- 7. A denied "soon" sign alone. Explain, but do not hide it. ---
    denied_soon = [match for match in soon_matches if match["negated"]]
    if denied_soon:
        return _result(
            SEVERITY_ROUTINE,
            [f"denied: {match['display']}" for match in denied_soon],
            negated=_unique([match["display"] for match in denied_soon]),
        )

    return _result(SEVERITY_ROUTINE, [])
