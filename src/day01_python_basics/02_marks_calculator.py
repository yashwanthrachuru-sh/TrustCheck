"""
Program 2 - Marks calculator
Week 1, Day 1: type conversion, arithmetic operators, output formatting.

What it does
------------
It reads 3 subject marks (out of 100). It prints the total, the average
and the percentage.

Operators we use:
    +   add
    /   divide (always gives a decimal number)
    //  divide and keep only the whole part
    %   remainder (also useful for percentages)

Run it with:
    python3 src/day01_python_basics/02_marks_calculator.py
"""

print("Marks Calculator")
print("-" * 20)

# float() converts text to a decimal number, for example "72.5" -> 72.5.
# We use float and not int because a mark may have a decimal part.
mark1 = float(input("Maths mark (out of 100): "))
mark2 = float(input("Physics mark (out of 100): "))
mark3 = float(input("Chemistry mark (out of 100): "))

# Add the three marks to get the total.
total = mark1 + mark2 + mark3

# The maximum total is 300, so we divide by 3 to get the average out of 100.
average = total / 3

# Percentage is the same number here, because each subject is out of 100.
# We keep it as a separate variable so the meaning is clear.
percentage = total / 300 * 100

# round(number, digits) cuts the decimals to the number of digits we ask for.
print()
print(f"Total      : {total:.2f} / 300")
print(f"Average    : {round(average, 2)}")
print(f"Percentage : {percentage:.2f}%")

# ---------------------------------------------------------------
# YOUR EXERCISE
# 1. Ask for a 4th subject and change the maximum total to 400.
# 2. Print the highest mark and the lowest mark.
#    Hint: max(a, b) and min(a, b) need only two values, so call them
#    twice, for example max(max(mark1, mark2), mark3).
# ---------------------------------------------------------------
