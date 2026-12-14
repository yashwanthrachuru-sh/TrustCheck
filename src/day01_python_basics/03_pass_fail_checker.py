"""
Program 3 - Pass / fail checker
Week 1, Day 1: if, elif, else and comparison operators.

What it does
------------
It reads one mark (0 to 100) and prints a pass/fail result and a grade.

Comparison operators:
    >   greater than
    >=  greater than or equal to
    <   less than
    <=  less than or equal to
    ==  equal to
    !=  not equal to

Run it with:
    python3 src/day01_python_basics/03_pass_fail_checker.py
"""

print("Pass / Fail Checker")
print("-" * 20)

mark = float(input("Enter your mark (0-100): "))

# Python checks each condition from top to bottom.
# It runs the first block that is True and skips the rest.
# The order matters: put the strictest condition first.
if mark >= 90:
    grade = "A+"
    result = "PASS"
elif mark >= 80:
    grade = "A"
    result = "PASS"
elif mark >= 70:
    grade = "B"
    result = "PASS"
elif mark >= 60:
    grade = "C"
    result = "PASS"
elif mark >= 40:
    grade = "D"
    result = "PASS"
elif mark >= 0:
    grade = "F"
    result = "FAIL"
else:
    # This runs only if every condition above was False.
    # A negative mark reaches here, so we catch the bad input.
    grade = "-"
    result = "INVALID MARK"

print()
print(f"Mark   : {mark}")
print(f"Result : {result}")
print(f"Grade  : {grade}")

# A small extra check with "and": two conditions at the same time.
if mark > 100:
    print("Note: marks above 100 are not possible. Please check your input.")

# ---------------------------------------------------------------
# YOUR EXERCISE
# 1. Add a condition for a mark above 100 that prints "INVALID MARK"
#    before the other checks. (Hint: if mark > 100.)
# 2. Print "Distinction" when the mark is 75 or more AND the grade is A or A+.
# ---------------------------------------------------------------
