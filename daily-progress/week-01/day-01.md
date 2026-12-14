# Week 1, Day 1 — Python fundamentals

Date: 14 December 2026
Time spent: ~2.5 hours planned

## Today's goals

Learn and use the basic building blocks of Python:

1. Variables
2. Data types
3. Input and output
4. Type conversion
5. Arithmetic operators
6. if / else conditions
7. elif conditions

## 1. Variables

A variable is a named box that holds a value.

```python
age = 21
```

- `age` is the name.
- `=` means "put the value on the right into the box on the left".
  It is not "is equal to" like in maths.
- `21` is the value.

Rules for names: letters, digits and `_` only; cannot start with a digit;
case matters (`Age` and `age` are different).

## 2. Data types

| Type | Example | Meaning |
|------|---------|---------|
| `str` | `"hello"` | text (string) |
| `int` | `21` | whole number |
| `float` | `72.5` | decimal number |
| `bool` | `True` / `False` | true or false |

Check the type with `type(x)`.

## 3. Input and output

- `print("text")` shows text.
- `input("question")` shows the question and waits for typing.
- **`input()` always returns a `str`**, even if the user types a number.
  This is the most common beginner bug.

## 4. Type conversion

Convert text to a number before maths:

```python
age_text = input("Age: ")   # "21"  (str)
age = int(age_text)         #  21   (int)
price = float("19.99")      # 19.99 (float)
label = str(7)              # "7"   (str)
```

Bad text gives an error: `int("twenty")` raises `ValueError`.
Week 5 will teach `try / except` to handle this safely.

## 5. Arithmetic operators

| Operator | Meaning | Example |
|----------|---------|---------|
| `+` | add | `2 + 3` → 5 |
| `-` | subtract | `5 - 2` → 3 |
| `*` | multiply | `4 * 3` → 12 |
| `/` | divide (decimal result) | `7 / 2` → 3.5 |
| `//` | divide, keep whole part | `7 // 2` → 3 |
| `%` | remainder | `7 % 2` → 1 |
| `**` | power | `2 ** 3` → 8 |

Order follows maths (PEMDAS). Use brackets to be clear: `(a + b) / 2`.

## 6. if / else and elif

```python
if mark >= 90:
    print("A+")
elif mark >= 80:
    print("A")
else:
    print("Other")
```

- Python checks from top to bottom.
- The first True block runs, the rest are skipped.
- So **put the strictest condition first**.
- Indentation (4 spaces) is part of the language.

Comparison operators: `> >= < <= == !=`
Logic operators: `and`, `or`, `not`

---

## Programs we built today

All files are in `src/day01_python_basics/`.

### Program 1 — `01_student_info.py`

**Goal:** read a name, an age and a course, then print a card.

**How it works:** `input()` collects text, `int()` converts the age,
an f-string `f"{name}"` puts values inside text, `type()` shows the data type.

**Test run:**

```
Name          : Asha
Age           : 21 years
Course        : B.Tech AI/ML
Target year   : 2029
```

**Why it matters for TrustCheck:** every feature starts by collecting and
printing information correctly.

### Program 2 — `02_marks_calculator.py`

**Goal:** read 3 marks, print total, average and percentage.

**How it works:** `float()` converts the marks, `+` makes the total,
`/ 3` makes the average out of 100, `:.2f` shows 2 decimals,
`round(x, 2)` also limits decimals.

**Test run (72, 68, 81):** total 221.00 / 300, average 73.67, percentage 73.67%.

**Why it matters:** the same arithmetic is used for accuracy, precision and
F1 score in Week 3 and Week 7.

### Program 3 — `03_pass_fail_checker.py`

**Goal:** read one mark and print pass/fail and a grade.

**How it works:** a chain of `if / elif / else` from the highest mark down.
The last `else` catches bad input such as a negative mark.

**Test runs:** 75 → PASS, grade B. −5 → INVALID MARK.

**Why it matters:** rule-based logic is the baseline we compare the ML model
against. If a simple rule already works, the model must beat it.

### Program 4 — `04_trustcheck_interaction.py`

**Goal:** the first small version of TrustCheck. Read a symptom, a confidence
rating (1–10) and the number of other sources the user would check (0–10).
Print the trust pattern and an answer style that fits it.

**Rules used today (simple, hand-written):**

| Condition | Pattern |
|-----------|---------|
| checks = 0 **and** confidence ≥ 8 | over-trusting |
| checks ≥ 3 | under-trusting |
| anything else | balanced |

**Test runs:**

| confidence | checks | pattern |
|-----------|--------|---------|
| 9 | 0 | over-trusting |
| 5 | 1 | balanced |
| 3 | 4 | under-trusting |

**Important:** this is **not** machine learning. It is a hand-written rule.
The real classifier (TF-IDF + scikit-learn) comes in Week 3. Today's program
is the baseline we must beat.

**Safety:** every run prints a safety note and escalation guidance, even when
the pattern is correct. This stays in the final app.

---

## Exercises for you

Do these yourself, then send me the code. I will review it.

**Exercise 1 (variables, input):**
Add a `city` variable and a `year of study` value to `01_student_info.py`.
Print both in the card.

**Exercise 2 (arithmetic):**
Change `02_marks_calculator.py` to use 4 subjects and a maximum of 400.
Also print the highest and lowest mark.

**Exercise 3 (conditions):**
In `03_pass_fail_checker.py`, add a check for a mark above 100 that prints
`INVALID MARK`. Then print `Distinction` when the mark is at least 75.

**Exercise 4 (full logic):**
In `04_trustcheck_interaction.py`, add the input
`Do you ask the AI for its source? (yes/no)`.
If the answer is `no` and confidence is 8 or more, the pattern must be
`over-trusting` even when the user checks 2 sources.

**Exercise 5 (explain):**
Write 3 sentences, in your own words, that explain why `input()` gives text
and not a number. Send them to me.

## Checks done today

- Python 3.12.3 found.
- Git 2.43.0 found.
- GitHub CLI 2.45.0 found.
- All four programs run without errors (tested with piped input).

## Pending

- Push the Day 1 commit to `https://github.com/yashwanthrachuru-sh/TrustCheck-AI`.
- Review the student's exercise answers.
- Day 2: strings, lists, loops and functions.
