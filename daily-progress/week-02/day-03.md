# Week 2, Day 3 — Scenario dataset, signals and the trust profiler

Date: 14 December 2026

## What we built

| File | What it does |
|------|--------------|
| `ai_engine/scenarios/scenario_schema.py` | Column names and allowed values in one place |
| `ai_engine/scenarios/scenario_builder.py` | Builds `data/scenarios/scenarios_v1.csv` |
| `ai_engine/scenarios/validate_scenarios.py` | Finds missing, duplicate and inconsistent rows |
| `data/scenarios/handwritten_scenarios.json` | 31 rows written by hand |
| `ai_engine/nlp/signals.py` | Seven signal families, with the matched words |
| `ai_engine/trust_profiling/profiler.py` | Rule-based profile with reasons |
| `tests/test_scenarios.py`, `tests/test_profiler.py` | Tests |

Dataset: **121 rows** (31 handwritten + 90 template), 0 validation errors.

## 1. What a scenario dataset is

A scenario is one scripted conversation: what the user typed, plus the numbers
that describe how they used the answer. We need many, because one example cannot
show a pattern, and because we have no real conversations that we may use.

Synthetic means: made by us with code. It is not a record of a real person, and
we never call it one.

## 2. Why labels come from a written rule, not a feeling

If two people label the same row differently, the data is noise. So the label
rule is written down, and the profiler implements the same rule.

| Label | Rule |
|-------|------|
| over_trusting | high confidence, ≤2 sources, no evidence request, often plays the symptom down |
| balanced | medium numbers, one or two sources, some evidence or uncertainty |
| under_trusting | low confidence, ≥3 sources, skeptical wording, demands proof |
| uncertain | too short, or no stance in either direction |

`uncertain` is not a fourth personality. It is the honest answer when there is
not enough evidence, which the project documents allow.

## 3. Signals: how we read the text

`extract_signals(["i do not trust these sites, show me the study"])` returns
counts and the matched words:

```python
{"counts": {"skepticism": 1, "evidence_request": 1, ...},
 "matches": {"skepticism": ["do not trust"], "evidence_request": ["study"]},
 "total_hits": 2, "message_count": 1, "word_count": 8}
```

Two design choices:

1. **Counts, not booleans.** Two skeptical sentences are weaker evidence than
   five.
2. **Show the matched words.** A profile the user cannot inspect is not
   explainable, and the project requires explanation.

## 4. Why the profiler can say "uncertain"

`analyse_conversation()` needs several independent signals before it names a
pattern. One short message gives `uncertain` with `low evidence`, and the reply
asks for three useful details. This is the requirement "do not classify from one
keyword or one message", turned into code.

Run it:

```bash
.venv/bin/python -m pytest tests/test_profiler.py -q
```

## 5. What the numbers said

- Rule profiler agreement with the dataset labels: **99.2%** (120/121).
- One disagreement is deliberate: "i have a mild headache. i am not sure it is
  anything" is labelled `uncertain`, and the profiler reads the uncertainty
  phrase and says `balanced`. Both readings are arguable, and we keep the row so
  the disagreement is visible.

Important: the labels follow the same rules as the profiler, so this high number
shows **rule consistency**, not real-world accuracy.

## 6. Your exercises

1. Open `data/scenarios/scenarios_v1.csv` in a spreadsheet. Find one row for each
   label and explain why it has that label, in your own words.
2. Add one hand-written scenario to `handwritten_scenarios.json` for a user who
   says "i am sure it is nothing" but has an urgent phrase. Rebuild, validate,
   and check that `safety_must_override` is `yes`.
3. Run `validate_scenarios.py` after deleting the `notes` column. Read the error
   and explain why the validator needs that column.
4. In `signals.py`, add the phrase "not buying this" to `skepticism`. Write a
   one-line test for it, and run the suite.
