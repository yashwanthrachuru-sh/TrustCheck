# TrustCheck — Project Overview

> The official title is **TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated
> Health Symptom Assistant**. The exact requirements are in
> [`requirements-extracted.md`](requirements-extracted.md), and the system plan
> is in [`architecture.md`](architecture.md). This page is the short summary.

## 1. One-sentence description

TrustCheck is a health symptom information assistant that estimates how a user
trusts AI answers (over-trusting, balanced, under-trusting) from their
consent-based interaction pattern, and then adapts how it explains health
information.

## 2. What problem does it solve?

People react to AI health answers in different ways:

- Some accept every answer without checking. This is **over-trusting**.
- Some check a reasonable amount, then decide. This is **balanced**.
- Some doubt every answer and never use it. This is **under-trusting**.

A fixed answer style fits none of these groups. TrustCheck measures the
interaction pattern from the chat, then changes the explanation style, for
example by adding sources and safety steps for over-trusting users.

## 3. Important limits

- TrustCheck is **not** a diagnosis tool. It is not a medical device.
- It does **not** diagnose mental health conditions. "Trust pattern" is a
  behaviour label from a model, not a clinical result.
- Every answer must include a safety note: when to see a doctor, and when to
  get emergency help.
- We use synthetic data, and we report the real measured accuracy of the model.
  We never invent results.

## 4. Main parts

| Part | Technology | Week |
|------|-----------|------|
| Data analysis | NumPy, Pandas | 2 |
| Trust pattern classifier | scikit-learn (TF-IDF + model) | 3 |
| Text processing and explanation | NLTK, TF-IDF | 4 |
| Backend API | FastAPI, SQLite | 5 |
| Frontend | HTML, CSS, JavaScript | 6 |
| Testing and evaluation | pytest, Matplotlib | 7 |
| Report and demo | README, docs, slides | 8 |

## 5. Data flow (planned)

```
User types symptoms
      |
      v
Interaction record (text, number of checks, confidence rating)
      |
      v
Feature extraction (TF-IDF + numeric features)
      |
      v
Trust pattern model  ->  over-trusting / balanced / under-trusting
      |
      v
Answer style chosen  ->  text + safety note + sources
      |
      v
Stored in SQLite for evaluation
```

## 6. Labels and features

Labels we want to predict (3 classes):

1. `over_trusting`
2. `balanced`
3. `under_trusting`

Simple features we can measure from an interaction:

- How many other sources the user says they would check.
- How confident the user is in the AI answer (1-10).
- Message length and question count.
- Whether the user asks for sources.

## 7. Success criteria

- Model accuracy clearly above the majority-class baseline on held-out
  synthetic data.
- Explanation of the model output for each prediction (for example the top
  words that pushed the decision).
- A working web page that shows the pattern, the answer and the safety note.
- A report that states real numbers from our own test split.

## 8. Roadmap

| Week | Focus |
|------|-------|
| 1 | Python fundamentals |
| 2 | NumPy, Pandas and data analysis |
| 3 | Machine learning basics and first model |
| 4 | NLP and explainable AI |
| 5 | FastAPI backend and SQLite |
| 6 | Frontend and integration |
| 7 | Testing, evaluation and improvements |
| 8 | Documentation, report, demo and viva |

## 9. Team

Student: B.Tech final year, AI/ML.
Guide: (to be filled).
