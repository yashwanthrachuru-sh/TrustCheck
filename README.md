# TrustCheck-AI

**An explainable, trust-calibrated AI health symptom information assistant**
using machine learning, natural language processing and adaptive communication.

> Status: Week 1 of 8 — Python fundamentals. The machine learning part is not
> built yet. This README shows only what really exists today.

---

## What is TrustCheck?

TrustCheck is a health symptom information assistant. It reads how a user
talks with the assistant (with consent) and estimates the user's trust pattern:

| Pattern | Meaning |
|---------|---------|
| Over-trusting | The user accepts the answer without checking anything else |
| Balanced | The user checks a few other sources, then decides |
| Under-trusting | The user doubts every answer and checks many sources |

The assistant then adapts its explanation, for example:

- Over-trusting user: show sources, limits and a clear "see a doctor" step.
- Balanced user: normal explanation with key points.
- Under-trusting user: shorter, clearer text and an explanation of why the
  answer is uncertain.

## Safety and ethics

- This is **not** a medical diagnosis tool and not a medical device.
- It does **not** diagnose psychological conditions. "Trust pattern" is a
  behaviour label from a model, not a clinical result.
- Every answer must include a safety note and escalation guidance.
- We use **synthetic data** and report real measured results. We do not
  invent datasets or results.
- We do not store personal information.
- Use of the chat pattern requires user consent.

## Technology stack

Python, NumPy, Pandas, scikit-learn, NLTK, TF-IDF, FastAPI, SQLite,
HTML/CSS/JavaScript, Matplotlib, Git/GitHub.

Technologies are added week by week. Only what is used is installed.

## Project structure

```
TrustCheck-AI/
├── README.md
├── requirements.txt
├── .gitignore
├── docs/
│   └── project-overview.md
├── data/
│   └── README.md
├── notebooks/
├── src/
│   └── day01_python_basics/
├── tests/
├── frontend/
├── backend/
└── daily-progress/
    └── week-01/
```

## What works today (Day 1)

Four beginner Python programs in `src/day01_python_basics/`:

| File | What it does |
|------|--------------|
| `01_student_info.py` | Reads student details and prints an information card |
| `02_marks_calculator.py` | Reads 3 marks, prints total, average and percentage |
| `03_pass_fail_checker.py` | Reads marks and prints pass/fail with a grade |
| `04_trustcheck_interaction.py` | Reads a symptom and trust answers, prints a trust pattern by simple rules |

Program 4 uses **simple if/elif rules only**. It is a teaching example, not the
ML model. The real model comes in Week 3.

## Run the programs

You need Python 3.10 or newer.

### Linux Mint

```bash
cd TrustCheck-AI
python3 src/day01_python_basics/01_student_info.py
```

### Windows (PowerShell or CMD)

```powershell
cd TrustCheck-AI
python src\day01_python_basics\01_student_info.py
```

No packages to install for Week 1.

## 8-week roadmap

| Week | Focus |
|------|-------|
| 1 | Python fundamentals |
| 2 | NumPy, Pandas and data analysis |
| 3 | Machine learning basics and first model |
| 4 | NLP and explainable AI |
| 5 | FastAPI backend and SQLite |
| 6 | Frontend and full integration |
| 7 | Testing, evaluation and improvements |
| 8 | Documentation, report, demo and viva |

Details: [docs/project-overview.md](docs/project-overview.md)

## Daily progress

Learning notes and code explanations are in
[`daily-progress/`](daily-progress/week-01/day-01.md).

## Licence

To be decided. Not yet open for reuse.
