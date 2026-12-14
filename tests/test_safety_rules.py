"""
Small test script for the safety layer.

We do not install pytest yet (Week 7), so this file uses plain asserts.
Run it from the project root:

    python3 tests/test_safety_rules.py

If every line prints PASS and the last line says "All tests passed",
the module works.
"""

import os
import sys

# Add the project root to the import path, so "ai_engine" can be found.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ai_engine.safety.safety_rules import (  # noqa: E402
    SAFETY_MESSAGES,
    SEVERITY_ROUTINE,
    SEVERITY_SOON,
    SEVERITY_URGENT,
    check_symptoms,
)

passed = 0


def check(name: str, condition: bool) -> None:
    """Print PASS or stop with an AssertionError."""
    global passed
    if condition:
        passed += 1
        print(f"PASS  {name}")
    else:
        raise AssertionError(f"FAILED: {name}")


# 1. A clear emergency must be urgent.
result = check_symptoms("I have chest pain and I cannot breathe")
check("chest pain is urgent", result["severity"] == SEVERITY_URGENT)
check("chest pain sets is_emergency", result["is_emergency"] is True)
check("chest pain returns matched words", result["matched"] != [])

# 2. Self-harm wording must be urgent.
result = check_symptoms("sometimes I want to kill myself")
check("self-harm is urgent", result["severity"] == SEVERITY_URGENT)

# 3. A "soon" case must not be urgent.
result = check_symptoms("there is blood in my stool")
check("blood in stool is see_doctor_soon", result["severity"] == SEVERITY_SOON)
check("see_doctor_soon is not an emergency", result["is_emergency"] is False)

# 4. A mild case must be routine, with no matched phrase.
result = check_symptoms("I have a mild headache after work")
check("mild headache is routine", result["severity"] == SEVERITY_ROUTINE)
check("routine has no matched phrase", result["matched"] == [])

# 5. Letter case and extra spaces must not hide a phrase.
check("upper case works", check_symptoms("CHEST PAIN")["severity"] == SEVERITY_URGENT)
check(
    "extra spaces work",
    check_symptoms("chest     pain")["severity"] == SEVERITY_URGENT,
)

# 6. Empty input must not crash.
result = check_symptoms("")
check("empty text is routine", result["severity"] == SEVERITY_ROUTINE)

# 7. The message is the fixed text, returned unchanged.
for severity in (SEVERITY_URGENT, SEVERITY_SOON, SEVERITY_ROUTINE):
    text = "x"
    if severity == SEVERITY_URGENT:
        text = "chest pain"
    elif severity == SEVERITY_SOON:
        text = "stiff neck"
    message = check_symptoms(text)["message"]
    check(f"message for {severity} is fixed", message == SAFETY_MESSAGES[severity])

# 8. We must never state a diagnosis.
for severity, message in SAFETY_MESSAGES.items():
    check(f"{severity} message avoids 'you have'", "you have" not in message.lower())
    check(f"{severity} message says it is not a diagnosis or cannot rule out",
          "not a diagnosis" in message.lower() or "cannot rule out" in message.lower())

print(f"\nAll tests passed ({passed} checks).")
