# Evaluation report (version 1.1)

All numbers below come from commands run in this repository on 2026-12-15.
Every dataset is synthetic. No real person, no real medical record and no
clinical measurement is involved.

Reproduce:

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m ai_engine.scenarios.validate_scenarios
.venv/bin/python -m ai_engine.evaluation.evaluate
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout
.venv/bin/python -m ai_engine.trust_profiling.ml_model
```

## 1. Development set (121 synthetic scenarios)

| Measure | Result |
|---------|--------|
| Safety severity agreement | 121/121 (100%) |
| Urgent cases detected | 23/23 (100%) |
| Safety override cases respected | 69/69 (100%) |
| Fixed safety text present word for word | 100% |
| Distinct reply styles (adaptive vs static) | 5 vs 1 |
| Rule-profiler agreement with dataset labels | 120/121 (99.2%) |
| Trained model, 25% holdout accuracy | 96.7% |
| Trained model, macro F1 | 0.968 |

These are **development** numbers. The rules were adjusted against this set, so
100% urgent recall here is not an independent result.

## 2. Held-out safety set (38 unseen cases at first run)

The cases were written before the first run and were not used to choose
patterns. Two runs are reported, because the first run was a real test.

| Measure | Run 1 (unseen) | Run 2 (after fixing run-1 gaps) |
|---------|----------------|---------------------------------|
| In acceptable range | 24/38 (63.2%) | 38/38 (100%) |
| Exact expected severity | 19/38 (50.0%) | 30/38 (79.0%) |
| Urgent recall | 7/15 (46.7%) | 14/15 (93.3%) |
| False negatives | 8 | 1 |
| False positives | 0 | 3 |

By category (run 2, in acceptable range): direct 8/8, paraphrase 9/9,
negation 6/6, ambiguous 6/6, multiple 5/5, style 4/4.

### What run 1 found

The matcher missed paraphrases such as "an elephant is standing on my chest",
"breathing has become a real struggle", "my face has gone numb", "the left side
of my body will not move", "my tongue and lips are puffing up", "I cannot stop
the bleeding", and short factual wording such as "a fever of 39 for four days".

The cause was the same each time: the patterns expected one exact word order or
one exact word. The fix added structural rules (chest word + sensation word) and
word-order-free patterns (any order, any tense).

### False negatives in run 2

- H15 "A sudden killer headache came on while I was cooking" returns
  "see a doctor soon" instead of urgent. The development set labels similar
  wording as "soon", so escalating here would make the two sets disagree. This
  is a known limitation. The case is never answered as "routine".

### False positives in run 2

- H13, H24, H25 describe a chest, heart or speech problem but were expected to
  be "soon". They return urgent. They are inside the acceptable range, and they
  are still counted as false positives in the report.

### Honest statement

Run 2 measures data the author had already seen. The clean held-out number for
the rewritten matcher is run 1: **46.7% urgent recall on unseen wording**. A
second set written by a different person is required before claiming more.

## 3. What the safety layer promises, and what it does not

Promises (tested):

- The safety check runs on every message, before any personalisation.
- The safety text is a fixed string. The profile, the reply builder and the
  optional LLM cannot edit or remove it.
- An urgent result suppresses the general causes list and the style paragraph.
- A denial of a warning sign never produces a silent "routine" answer.
- Doubt ("not sure whether ...") does not weaken a warning sign.

Does not promise:

- That it catches every emergency. It cannot.
- That its severities are medically correct. No clinician reviewed them.
- Any effect on user anxiety or trust. That needs a consented user study.

## 4. Application verification (2026-12-15)

- `pytest`: 103 passed, 1 warning (Starlette TestClient deprecation).
- Dataset validation: 121 scenarios checked, 0 errors, 1 warning (`uncertain`
  has 4 rows, which is intentional).
- Frontend production build (`npm run build`): success, 47 modules.
- Headless Chrome journey against the running FastAPI app: register, consent,
  routine chat, urgent chat, new conversation, dashboard, trust profile,
  history, evaluation, about, mobile landing and chat. All pages rendered real
  backend data; no JavaScript page errors; the only console message was the
  expected 401 from `/api/auth/me` before sign-in. No horizontal overflow at
  390px width.
- Screenshots are in `docs/screenshots/` and the page-by-page guide is in
  `docs/ui.md`.

This verification shows the app works end to end. It does not add any
clinical or user-study evidence.

## 5. Remaining issues

1. Pattern lists are still incomplete for unusual wording; the held-out run
   proves this (46.7% on first contact).
2. A sudden severe headache is answered as "soon", not urgent.
3. Negation is scoped to one clause; a very long sentence can misplace it.
4. Over-triage exists by design: any sentence that denies an urgent sign gets a
   "see a doctor soon" note.
5. The dataset labels and the rules share one author, so agreement is high by
   construction.
6. The trained model shares templates between train and test, so 96.7% is
   optimistic.
7. No user study, no clinician review, no real patient data.
