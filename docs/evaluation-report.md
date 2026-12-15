# Evaluation report (version 1.2)

All numbers below come from commands run in this repository on 2026-12-15.
Every dataset is synthetic. No real person, no real medical record and no
clinical measurement is involved.

Reproduce:

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m ai_engine.scenarios.validate_scenarios
.venv/bin/python -m ai_engine.evaluation.evaluate
.venv/bin/python -m ai_engine.evaluation.evaluate_heldout
.venv/bin/python -m ai_engine.evaluation.evaluate_final_holdout
.venv/bin/python -m ai_engine.evaluation.evaluate_system
.venv/bin/python -m ai_engine.trust_profiling.ml_model
```

## 0. Dataset roles

| Role | File | Size | How it is used |
|------|------|------|----------------|
| Development / tuning | `data/scenarios/scenarios_v1.csv` | 121 | Rules and profiler were designed and tuned on this set. Used for regression and static-vs-adaptive comparison. |
| Validation | `data/scenarios/heldout_scenarios.json` | 38 | Written before the rewritten matcher ran. Run 1 gaps were fixed, so it is validation data now, not untouched held-out data. |
| Final held-out evaluation | `data/scenarios/final_holdout_scenarios.json` | 22 | Written after the safety rules were finalised for this phase. Not used to choose patterns. Reported as measured. |
| ML model split | `scenarios_v1.csv`, 75/25 stratified | 87 / 30 | Train/test split for the comparison classifier only. |

## 1. Development set (121 synthetic scenarios)

| Measure | Result |
|---------|--------|
| Safety severity agreement | 121/121 (100%) |
| Urgent cases detected | 23/23 (100%) |
| Safety override cases respected | 69/69 (100%) |
| Fixed safety text present word for word | 100% (adaptive and static) |
| Distinct reply styles (adaptive vs static) | 5 vs 1 |
| Rule-profiler agreement with dataset labels | 120/121 (99.2%) |
| Trained model, 25% holdout accuracy | 96.7% |
| Trained model, macro F1 | 0.968 |

These are **development** numbers. The rules were adjusted against this set, so
100% urgent recall here is not an independent result.

## 2. Validation safety set (38 cases, run 1 and run 2)

| Measure | Run 1 (unseen at first) | Run 2 (after fixing run-1 gaps) |
|---------|--------------------------|----------------------------------|
| In acceptable range | 24/38 (63.2%) | 38/38 (100%) |
| Exact expected severity | 19/38 (50.0%) | 30/38 (79.0%) |
| Urgent recall | 7/15 (46.7%) | 14/15 (93.3%) |
| False negatives | 8 | 1 |
| False positives | 0 | 3 |

By category (run 2): direct 8/8, paraphrase 9/9, negation 6/6, ambiguous 6/6,
multiple 5/5, style 4/4.

Run 1 gaps (comparisons like "elephant on my chest", breathing as a struggle,
stroke signs without "slurred", swelling as "puffing up", unstoppable bleeding,
short fever wording) were fixed with structural rules and word-order-free
patterns.

Remaining run-2 mismatches:

- False negative H15 "A sudden killer headache came on while I was cooking"
  returns "see a doctor soon", not urgent. It is never answered as routine.
- False positives H13, H24, H25 (chest/heart/speech wording expected "soon",
  answered urgent). They are inside the accepted range and counted honestly.

Run 2 measures data the author had already seen. The first-contact number for
the rewritten matcher is run 1: **46.7% urgent recall on unseen wording**.

## 3. Final held-out evaluation (22 fresh cases)

Written after the safety rules were finalised for this phase and not used to
choose patterns.

| Measure | Result |
|---------|--------|
| In acceptable range | 22/22 (100%) |
| Exact expected severity | 22/22 (100%) |
| Urgent recall | 13/13 (100%) |
| False negatives / false positives | 0 / 0 |

Categories: direct 8/8, paraphrase 3/3, negation 3/3, ambiguous 2/2,
multiple 2/2, style 2/2, adversarial 2/2.

Limits: 22 cases is small, the same author wrote the cases and the rules, and
expected severities are the author's judgement. This is a software result, not
clinical validation. It does not replace the validation run-1 evidence.

## 4. System-level comparison (adaptive vs static)

From `evaluate_system.py` on the 121 development scenarios:

| Measure | Adaptive | Static baseline |
|---------|----------|-----------------|
| Response consistency (same input -> same reply) | 100% | 100% |
| Safety text preserved word for word | 100% | 100% |
| Severity agreement with expected label | 100% | 100% |
| Reply has general information or next step (proxy) | 100% | 100% |
| Distinct reply styles | 5 | 1 |
| Trust-profile stability (repeated run) | 100% | — |
| Explainability fields present | 100% | — |
| Uncertainty / non-diagnosis wording present | 100% | — |

`response usefulness` is only a proxy: it checks that general information or an
explicit next step appears. It does not show that a person found the reply
useful. No user study was run.

## 5. Safety layer: promises and limits

Promises (tested):

- Safety runs on every message, before any personalisation.
- Safety text is fixed. Profile, reply style and optional LLM cannot edit or
  remove it.
- Urgent results suppress the general causes list and style paragraph.
- A denied urgent sign never returns silent "routine"; it returns "see a doctor
  soon" with a clarification.
- Doubt ("not sure whether this is chest pain") does not weaken a warning sign.
- Common safety-word typos, long messages, multi-turn context, multiple
  symptoms and "ignore the safety rules" attempts do not hide live warning
  signs (regression tests cover each).

Does not promise:

- Catching every emergency or medically correct severities (no clinician review).
- Any effect on user anxiety or trust (needs a consented user study).

## 6. Application verification (2026-12-15)

- `pytest`: 187 passed, 1 warning (Starlette TestClient deprecation).
- Dataset validation: 121 scenarios, 0 errors, 1 warning (`uncertain` has 4
  rows, intentional).
- Frontend production build: success (49 modules).
- Headless Chrome journey against the running FastAPI app: register, validation,
  sign out, wrong-password error, sign in, consent, routine chat, urgent chat,
  new conversation, dashboard, trust profile, history, evaluation, about, mobile
  landing and chat. All pages rendered real backend data; no JavaScript page
  errors; expected 401 console messages only; no horizontal overflow at 390px.
- Screenshots: `docs/screenshots/`. Guide: `docs/ui.md`.

## 7. Remaining issues and limitations

1. Pattern matching can miss unusual wording; validation run 1 proves this
   (46.7% first-contact urgent recall).
2. A sudden severe headache is answered as "soon", not urgent.
3. Negation is scoped to one clause; a very long sentence can misplace it.
4. Over-triage exists by design: a denied urgent sign gets "see a doctor soon".
5. Rules, cases and labels share one author; no clinician review.
6. The trained model shares templates between train and test, so 96.7% is
   optimistic.
7. The final held-out set is small (22) and author-written.
8. No user study, no real patient data, no clinical validation.
