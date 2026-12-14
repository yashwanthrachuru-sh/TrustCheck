"""
General health information used by the response engine.

Rules for this file
-------------------
1. It gives GENERAL information only. It never says "you have X".
2. It never lists diseases as a ranked answer. Severe causes are mentioned only
   as "seek care" reasons, not as guesses.
3. It names no medicine and no dose.
4. Every topic ends with a "when to get help" line.

Why we write it ourselves: an LLM can invent medical facts. Fixed text that we
reviewed cannot. The LLM (optional) may only reword the style, never the facts.
"""

# Each topic has keyword triggers and fixed content.
# "factors" = common, general explanations. "self_care" = low-risk general
# steps. "get_help" = when a professional should look at it.
TOPICS = {
    "headache": {
        "keywords": ["headache", "head hurts", "migraine", "head pain"],
        "label": "headache",
        "factors": [
            " dehydration or skipped meals",
            " poor sleep, stress, or long screen time",
            " tension in the neck and shoulders",
            " a mild infection such as a cold",
        ],
        "self_care": [
            "drink water and eat regularly",
            "take breaks from screens and rest in a quiet room",
            "keep a short note of when it starts and what you did before it",
        ],
        "get_help": "a headache is sudden and very severe, comes with fever and a stiff neck, follows a head injury, or keeps getting worse.",
    },
    "chest": {
        "keywords": ["chest pain", "chest tightness", "chest pressure", "heart"],
        "label": "chest symptoms",
        "factors": [
            " muscle strain from exercise or posture",
            " indigestion or reflux",
            " stress and fast breathing",
        ],
        "self_care": [
            "stop the activity and sit down",
            "note when it started and what you were doing",
        ],
        "get_help": "chest pain or tightness appears with breathlessness, sweating, nausea, or pain in the arm or jaw. Treat that as an emergency and get help now.",
    },
    "breathing": {
        "keywords": ["cannot breathe", "can't breathe", "shortness of breath", "breathless", "wheez"],
        "label": "breathing changes",
        "factors": [
            " a blocked nose during a cold",
            " heavy exercise or very cold air",
            " anxiety, which can change how fast you breathe",
        ],
        "self_care": [
            "sit upright and stay calm",
            "move away from smoke or dust",
        ],
        "get_help": "breathing is hard at rest, your lips look blue, you cannot finish a sentence, or it started suddenly. Get emergency help.",
    },
    "fever": {
        "keywords": ["fever", "temperature", "chills", "hot and cold"],
        "label": "fever",
        "factors": [
            " a common viral infection",
            " a throat, ear, or urine infection",
            " heat exposure or dehydration",
        ],
        "self_care": [
            "drink fluids often",
            "rest, and check the temperature twice a day",
            "wear light clothing and keep the room cool",
        ],
        "get_help": "the fever is high, lasts more than three days, or comes with a stiff neck, a rash that does not fade, confusion, or trouble breathing.",
    },
    "cough": {
        "keywords": ["cough", "coughing", "sore throat", "throat"],
        "label": "cough or sore throat",
        "factors": [
            " a common cold or flu",
            " dry air, dust, or smoke",
            " post-nasal drip from a blocked nose",
        ],
        "self_care": [
            "drink warm fluids",
            "avoid smoke and dusty rooms",
            "rest your voice",
        ],
        "get_help": "a cough lasts more than three weeks, you cough up blood, or you have chest pain, weight loss, or breathlessness.",
    },
    "stomach": {
        "keywords": ["stomach", "abdomen", "nausea", "vomit", "diarrhea", "diarrhoea", "belly"],
        "label": "stomach symptoms",
        "factors": [
            " something you ate",
            " a short infection of the gut",
            " reflux or indigestion",
            " stress",
        ],
        "self_care": [
            "take small sips of water or oral rehydration fluid",
            "eat plain food when you feel ready",
            "avoid alcohol and very fatty food for a day or two",
        ],
        "get_help": "the pain is severe or only on one side, you cannot keep fluids down, you see blood, or the pain comes with fever.",
    },
    "skin": {
        "keywords": ["rash", "itch", "skin", "hives", "bump"],
        "label": "skin change",
        "factors": [
            " contact with a new soap, fabric, or plant",
            " dry skin or heat",
            " a mild allergic reaction",
        ],
        "self_care": [
            "wash the area with plain water",
            "avoid scratching and new products",
            "note anything new you used in the last two days",
        ],
        "get_help": "the rash spreads fast, comes with swelling of the lips or throat, or you feel unwell. That can be an emergency.",
    },
    "joint": {
        "keywords": ["knee", "back", "joint", "shoulder", "ankle", "wrist", "sprain", "muscle"],
        "label": "joint or muscle pain",
        "factors": [
            " a strain from activity or a new movement",
            " poor posture or an unsuitable chair",
            " a small injury you did not notice at the time",
        ],
        "self_care": [
            "rest the area and avoid the movement that hurts",
            "use a cold pack for 15 minutes at a time in the first two days",
            "return to activity slowly",
        ],
        "get_help": "you cannot move the joint, it is very swollen or hot, you feel numbness, or the pain does not improve in two weeks.",
    },
    "dizzy": {
        "keywords": ["dizzy", "dizziness", "lightheaded", "faint", "vertigo"],
        "label": "dizziness",
        "factors": [
            " standing up quickly",
            " not enough food or water",
            " a inner-ear problem",
        ],
        "self_care": [
            "sit or lie down until it passes",
            "drink water and eat something",
            "stand up slowly",
        ],
        "get_help": "you faint, you cannot walk, it comes with chest pain, slurred speech, or weakness on one side. Get help now.",
    },
    "urine": {
        "keywords": ["urinate", "urine", "pee", "bladder"],
        "label": "urinary symptoms",
        "factors": [
            " a urine infection",
            " not drinking enough",
            " irritation from soap or clothing",
        ],
        "self_care": [
            "drink water through the day",
            "avoid holding urine for long periods",
        ],
        "get_help": "you see blood, you have fever or back pain, or the pain is strong. A urine test is often needed.",
    },
    "general": {
        "keywords": [],
        "label": "your symptoms",
        "factors": [
            " a mild, common illness",
            " sleep, food, stress, or activity changes",
            " a symptom that needs a professional to check",
        ],
        "self_care": [
            "write down when it started and what makes it better or worse",
            "rest, drink water, and keep normal meals",
            "watch for two or three days",
        ],
        "get_help": "the symptom is new and strong, it gets worse quickly, or you feel generally unwell.",
    },
}


def find_topic(text: str) -> dict:
    """Pick the topic whose keywords appear in the text.

    The longest matching keyword wins, so "chest pain" beats "pain".
    If nothing matches, the general topic is used.
    """
    lowered = text.lower()
    best_topic = TOPICS["general"]
    best_length = 0
    for topic in TOPICS.values():
        for keyword in topic["keywords"]:
            if keyword in lowered and len(keyword) > best_length:
                best_topic = topic
                best_length = len(keyword)
    return best_topic
