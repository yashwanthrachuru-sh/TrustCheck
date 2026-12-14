# TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated Health Symptom Assistant

An explainable, trust-calibrated AI health symptom information assistant.
Final-year B.Tech (CSM / AI-ML) project.

> **Status: early build (Day 2).** The safety layer and the Day 1 Python
> programs exist and are tested. The NLP engine, trust profiler, API, database
> and web interface are not built yet. This README lists only what is real.

---

## 1. The problem

Commercial AI symptom checkers answer with the same fixed style for every user.
People react to that answer in very different ways:

- **Over-trusting / anxious:** takes the answer as a verdict and becomes more
  worried. This is *cyberchondria*: anxiety from online health searching that
  grows with trust in the tool, not with how correct the tool is.
- **Balanced:** reads the answer, checks a source or two, then decides.
- **Under-trusting / skeptical:** doubts everything, and may ignore a useful
  warning.

The 2021 Oxford study on symptom-checker explanations (cited in the project
pitch) found that checkers give "how" explanations when users understand
"why" explanations better, and it asks for explanations adapted to each user.
That request is still open.

## 2. What TrustCheck does

1. The user describes symptoms in a web chat.
2. With consent, the system analyses the conversation: emotional change,
   repeated questions, worried or catastrophic wording, uncertainty.
3. It estimates an **interaction profile**: over-trusting, balanced, or
   under-trusting. It shows the signals that produced that profile.
4. It adapts how it explains: calm and bounded for the over-trusting user,
   normal for balanced, more reasoning and evidence for the skeptical user.
5. **Safety runs first and wins.** A fixed rule-based layer checks for
   concerning symptoms and adds a message that the adaptation may never
   weaken or remove.
6. An evaluation compares a static chatbot with TrustCheck on the same
   simulated scenarios.

## 3. What it is not

- Not a diagnosis system, and not a medical device.
- It does not detect psychological or medical conditions. "Trust pattern" is a
  behaviour label from a simple rule set, not a clinical result.
- It does not store real medical records.
- No fabricated data, no fabricated results. Every number in the report will
  come from our own runs and will say what produced it.

## 4. Repository layout

```text
TrustCheck/
├── README.md
├── requirements.txt
├── .gitignore
├── docs/
│   ├── source/                 The project documents (abstract, pitch)
│   ├── requirements-extracted.md   What the documents require
│   ├── architecture.md         System plan and data flow
│   └── project-overview.md
├── ai_engine/
│   ├── safety/                 Rule-based safety triage  (built)
│   ├── nlp/                    Text features             (Week 3)
│   ├── trust_profiling/        Profile from signals      (Week 3)
│   ├── response_engine/        LLM adapter + fallback    (Week 4)
│   └── evaluation/             Static vs adaptive        (Week 7)
├── backend/                    FastAPI (Week 5)
├── frontend/                   React app (Week 6)
├── data/
│   ├── scenarios/              Safety scenarios (Week 2)
│   └── synthetic/              Generated data (Week 2)
├── notebooks/
├── src/day01_python_basics/    Learning programs (Day 1)
├── tests/
└── daily-progress/
```

## 5. What works today

| Part | File | Check |
|------|------|-------|
| Safety triage (urgent / see a doctor soon / routine) | `ai_engine/safety/safety_rules.py` | 20 asserts pass |
| Student info program | `src/day01_python_basics/01_student_info.py` | runs |
| Marks calculator | `src/day01_python_basics/02_marks_calculator.py` | runs |
| Pass/fail checker | `src/day01_python_basics/03_pass_fail_checker.py` | runs |
| Trust interaction demo (rules only, not ML) | `src/day01_python_basics/04_trustcheck_interaction.py` | runs |

## 6. How to run

Python 3.10 or newer is needed. There are no third-party packages yet.

```bash
# Linux Mint
cd TrustCheck
python3 tests/test_safety_rules.py
python3 src/day01_python_basics/04_trustcheck_interaction.py
```

```powershell
# Windows
cd TrustCheck
python tests\test_safety_rules.py
python src\day01_python_basics\04_trustcheck_interaction.py
```

## 7. Safety layer behaviour (version 0)

`check_symptoms(text)` returns:

```python
{
  "severity": "urgent" | "see_doctor_soon" | "routine",
  "matched": ["chest pain"],
  "message": <fixed safety text>,
  "is_emergency": True | False,
}
```

The message text lives in `SAFETY_MESSAGES` and is returned unchanged.
Rules are simple phrase matching. Known limits: it can miss a case that uses
other words, it can fire on a phrase used in a different sense, and negation is
not handled yet ("no chest pain" still fires). These limits go in the report.

## 8. Roadmap

| Week | Work |
|------|------|
| 1 | Environment, Python fundamentals, project start, safety module |
| 2 | Scenario and synthetic datasets, Pandas and NumPy analysis |
| 3 | NLP features and rule-based trust profiling |
| 4 | Adaptive response engine, LLM adapter and fallback |
| 5 | FastAPI backend, SQLite, consent and privacy controls |
| 6 | React frontend and integration |
| 7 | Testing, evaluation, charts and analytics dashboard |
| 8 | Documentation, report, presentation and viva |

## 9. Documents

- Requirements from the project documents: `docs/requirements-extracted.md`
- Architecture: `docs/architecture.md`
- Daily notes: `daily-progress/week-01/`
