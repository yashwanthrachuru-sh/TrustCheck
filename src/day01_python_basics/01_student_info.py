"""
Program 1 - Student information card
Week 1, Day 1: variables, data types, input, output, type conversion.

What it does
------------
It asks for a name, an age and a course. It then prints one clean card.

Run it with:
    python3 src/day01_python_basics/01_student_info.py
"""

# input() shows a prompt and gives back TEXT (a string).
# We put that text in a variable. A variable is just a named box.
name = input("Enter your name: ")

# input() always gives text, so we must convert it to a whole number.
# int() changes text like "20" into the number 20.
# If the user types "twenty", int() stops with a ValueError.
age = int(input("Enter your age: "))

course = input("Enter your course: ")

# A year variable holds a number now, so maths works.
graduation_year = 2026 + (4 - 1)  # just an example calculation

# f-string: text with {variables} inside.
# Python replaces {name} with the value of name.
print()
print("=" * 34)
print("STUDENT INFORMATION CARD")
print("=" * 34)
print(f"Name          : {name}")
print(f"Age           : {age} years")
print(f"Course        : {course}")
print(f"Target year   : {graduation_year}")
print("=" * 34)

# type() tells us the data type of a variable.
print(f"\nDebug: age is type {type(age)}, name is type {type(name)}")

# ---------------------------------------------------------------
# YOUR EXERCISE
# Add a "city" variable and print it in the card.
# Then ask for the year of study (1-4) and print "Year of study".
# Run the program again and test with your own answers.
# ---------------------------------------------------------------
