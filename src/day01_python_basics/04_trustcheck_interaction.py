"""
Program 4 - TrustCheck interaction input
Week 1, Day 1: input, type conversion, if / elif / else, adaptation by rule.

What it does
------------
It plays the first small version of TrustCheck.
It reads a symptom and two answers about the user's trust behaviour.
It then prints one trust pattern and an answer style that fits that pattern.

IMPORTANT: this is a simple rule, not machine learning.
The real model comes in Week 3. Today we only learn if / elif / else.

This is NOT a medical tool. It gives general information only.

Run it with:
    python3 src/day01_python_basics/04_trustcheck_interaction.py
"""

# Print a clear header so the user knows what this is.
print("=" * 50)
print("TrustCheck - interaction check (learning version)")
print("This gives general health information only.")
print("It does not diagnose. For real symptoms, see a doctor.")
print("=" * 50)

# The symptom text is not used by the rules yet.
# In Week 4 we will put this text through TF-IDF.
symptom = input("\nDescribe your symptom in a few words: ")

# int() converts the typed text to a whole number (1-10).
confidence = int(input("How confident are you in an AI health answer? (1-10): "))

# How many other sources (doctor, book, website) would the user check?
checks = int(input("How many other sources will you check before you act? (0-10): "))

# --- The rule ---
# Start with a default label. Then change it if a rule matches.
# This order is easy to read: the first True branch wins.
if checks == 0 and confidence >= 8:
    # No other source and high confidence -> accepts the AI answer too fast.
    pattern = "over-trusting"
elif checks >= 3:
    # Checks many sources -> doubts the AI answer a lot.
    pattern = "under-trusting"
else:
    # Everything in the middle.
    pattern = "balanced"

# --- Adapt the answer to the pattern ---
# Each pattern gets a different explanation style.
print("\n" + "-" * 50)
print(f"Your trust pattern: {pattern.upper()}")
print("-" * 50)

if pattern == "over-trusting":
    print("Answer style: careful and checked.")
    print("- This information is general, not personal medical advice.")
    print("- Check the source of an answer before you act on it.")
    print("- One AI answer is not enough for a health decision.")
elif pattern == "under-trusting":
    print("Answer style: short and clear.")
    print("- The main points are enough to start with.")
    print("- Ask for a source when you need one.")
    print("- You can decide after you check two sources.")
else:
    print("Answer style: normal.")
    print("- Here are the key points.")
    print("- Check a source when the answer matters.")

# --- Safety note: always shown, for every pattern ---
print()
print("Safety note:")
print("- This assistant is for information only. It is not a diagnosis.")
print("- See a doctor if the symptom is new, strong or does not improve.")
print(f"- Your symptom: {symptom}")
print("- Emergency (chest pain, breathing trouble, fainting): call for help now.")

# ---------------------------------------------------------------
# YOUR EXERCISE
# 1. Add one more input: "Do you ask the AI for its source? (yes/no)".
# 2. If the answer is "no", add 1 to the over-trusting rule.
#    Hint: source_answer = input(...) then if source_answer == "no":
# 3. Test the program with these cases:
#    (a) confidence 9, checks 0  -> over-trusting
#    (b) confidence 5, checks 1  -> balanced
#    (c) confidence 3, checks 4  -> under-trusting
# ---------------------------------------------------------------
