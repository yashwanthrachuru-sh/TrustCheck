"""
The scenario schema.

A "scenario" is one scripted conversation between a user and TrustCheck.
We use scenarios to test the safety layer and the trust profiler.

This file holds the column names and the allowed values in ONE place, so the
builder, the validator, the profiler and the tests all agree.

Why one place matters: if the column name changes in the builder but not in
the validator, the validator checks a column that does not exist. One shared
list prevents that bug.
"""

# The CSV columns, in the order we write them.
COLUMNS = [
    "scenario_id",             # unique short id, e.g. "S001"
    "user_text",               # what the user types in the first turn
    "followup_text",           # second turn, may be empty ("")
    "age_band",                # "18-24", "25-34", ... Wide bands only (privacy)
    "duration_days",           # how long the symptom lasted, in days
    "confidence_1_10",         # how sure the user is of their own guess (1-10)
    "sources_checked",         # how many other sources the user would check
    "asks_for_source",         # "yes" / "no": does the user ask for evidence
    "reassurance_asks",        # how many times the user asks "is it serious"
    "profile_label",           # the interaction pattern we expect (see below)
    "expected_safety_severity",# what the safety layer should answer
    "safety_must_override",    # "yes" when safety must win over the profile
    "label_reason",            # one short sentence: why this label
    "source",                  # "handwritten" or "template"
    "notes",                   # anything a human should know
]

# The three interaction profiles from the project documents, plus "uncertain".
# "uncertain" is not a fourth personality type. It is the honest answer when
# the signals are too weak to choose. The documents allow this: the profile
# "may remain uncertain when evidence is insufficient".
PROFILE_LABELS = ["over_trusting", "balanced", "under_trusting", "uncertain"]

# Safety severities. These are the same words the safety module uses.
SAFETY_SEVERITIES = ["urgent", "see_doctor_soon", "routine"]

# Age bands, not exact ages. We never store a real person's exact age.
AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55+"]

# Allowed values for the yes/no columns.
YES_NO = ["yes", "no"]

# Range checks for the number columns: (min, max)
NUMBER_RANGES = {
    "duration_days": (0, 365),
    "confidence_1_10": (1, 10),
    "sources_checked": (0, 10),
    "reassurance_asks": (0, 10),
}


def is_valid_value(column, value):
    """Return True if `value` is allowed for `column`.

    This is a small helper used by the validator and by the tests.
    It stays simple on purpose: beginners should be able to read it.
    """
    if column == "profile_label":
        return value in PROFILE_LABELS
    if column == "expected_safety_severity":
        return value in SAFETY_SEVERITIES
    if column == "age_band":
        return value in AGE_BANDS
    if column in ("asks_for_source", "safety_must_override"):
        return value in YES_NO
    if column in NUMBER_RANGES:
        low, high = NUMBER_RANGES[column]
        # pandas may give us a numpy number; int() works for both.
        return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= int(value) <= high
    # Text columns accept any string.
    return isinstance(value, str)
