# Week 2, Day 6 — Safety review, held-out evaluation and premium UI

Date: 15 December 2026

## 1. What we finished

| Area | Work |
|------|------|
| Dataset validation | Confirmed 121 rows, 0 errors, 1 intentional warning (`uncertain` has 4 rows). Added validator regression tests (bad label, duplicate id, bad number, empty dataset, blank required value, contradicting safety, weak-evidence warning). |
| Safety engine | Clause-level negation and doubt, paraphrased warning signs, structural chest-sensation rule, danger pairs, conservative denial handling. |
| Held-out evaluation | 38 separate synthetic cases in 6 categories, no overlap with the development CSV, evaluation script and tests. |
| UI redesign | New design system, shared Layout and Icons, redesigned Landing, Auth, Chat, Dashboard, History, Privacy, Evaluation and About, plus a new Trust profile page. |
| API integration | Evaluation endpoint now returns held-out results too. Dashboard and profile pull real backend data. |
| Docs | Updated README, architecture, API, dataset and evaluation report; added `docs/safety.md` and `docs/ui.md`. |

## 2. Dataset validation errors (from the earlier report)

The previous run reported 121 rows, 8 errors and 1 warning. The fixes were:

- Invalid profile labels, out-of-range numbers, missing required text and
  contradicting `safety_must_override` values in the affected rows were
  corrected.
- The validator was extended so each class of error has a test that proves the
  check still works (see `tests/test_scenarios.py`).
- Final result: **0 errors**, **1 warning** (`uncertain` has only 4 rows). That
  warning is kept on purpose: the label is honest when evidence is weak, and the
  test suite documents it instead of hiding it.

## 3. Safety engine test cases

```text
I have chest pain.                              -> urgent
I don't have chest pain.                        -> see_doctor_soon + denial + clarification
I am not sure whether this is chest pain.       -> urgent (doubt, not denial)
My chest feels tight.                           -> urgent
There is no pain, but I feel pressure.          -> see_doctor_soon + ambiguous note
I do not think it is chest pain, but my chest feels heavy -> urgent
```

A denial never gives a silent `routine`. Safety text is fixed and cannot be
changed by style or the optional model.

## 4. Held-out results (honest version)

- 38 cases: 38/38 in acceptable range, 30/38 exact, urgent recall 14/15
  (93.3%), 1 false negative (H15 sudden killer headache -> soon), 3 false
  positives inside the accepted range (H13, H24, H25).
- Run 1 on unseen wording scored only 46.7% urgent recall. The gaps it found
  were fixed, so run 2 is not a clean unseen score. Both numbers are published.

## 5. UI and integration check

Drove the built app in headless Chrome with a fresh account:

- Register -> validation errors shown -> password toggle works -> lands on
  privacy with success message.
- Accept terms -> save -> chat.
- Routine message -> reply starts with the fixed safety note, tag "General
  information".
- Urgent message -> red safety banner, fixed SAFETY ALERT first, style paused.
- New conversation resets the page.
- Dashboard, trust profile, history, evaluation and about all load real data.
- Mobile 390px: no horizontal overflow; menu opens; empty-chat heading visible.

Bug found by screenshot review: the empty chat auto-scrolled to the bottom on
mobile and hid its heading. Fixed by not scrolling when the message list is
empty and by letting the empty state grow. Another fix: the profile page had a
duplicate panel and an empty model card; it now shows one clear estimate and a
signal explanation.

## 6. Checks run

```bash
.venv/bin/python -m pytest -q                            # 103 passed
.venv/bin/python -m ai_engine.scenarios.validate_scenarios  # 0 errors, 1 warning
.venv/bin/python -m ai_engine.evaluation.evaluate
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout
.venv/bin/python -m ai_engine.trust_profiling.ml_model
cd frontend && npm run build                              # success
```

## 7. Next session

- Write a second held-out set with different wording habits.
- Ask a clinician to review warning signs and severities.
- Optional: run the consent-based user study if approved.
