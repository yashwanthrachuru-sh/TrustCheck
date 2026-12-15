# The synthetic scenario dataset

File: `data/scenarios/scenarios_v1.csv` (121 rows).
Built by `ai_engine/scenarios/scenario_builder.py` from
`data/scenarios/handwritten_scenarios.json` plus template rows.

## 1. Why this dataset exists

A scenario is one scripted conversation. We need many of them for three jobs:

1. Test the safety layer: does it catch urgent text, and does it stay quiet for
   harmless text?
2. Test the trust profiler: does it pick the right pattern from the signals?
3. Compare the static baseline with the adaptive assistant on the same input.

We have no real user conversations, and we must not invent participant results.
So the data is **synthetic**: a person wrote 31 rows, and a seeded generator
wrote 90 template rows. No row describes a real person.

## 2. Columns

| Column | Meaning |
|--------|---------|
| `scenario_id` | `S001` … unique |
| `user_text` | The first user turn |
| `followup_text` | A second turn, may be empty |
| `age_band` | Wide band only (18-24 … 55+). Never an exact age |
| `duration_days` | How long the symptom lasted |
| `confidence_1_10` | How sure the user is of their own guess |
| `sources_checked` | How many other sources the user would check |
| `asks_for_source` | `yes` / `no` |
| `reassurance_asks` | How many times the user asks "is it serious" |
| `profile_label` | Expected interaction pattern |
| `expected_safety_severity` | What the safety layer should answer |
| `safety_must_override` | `yes` when safety must win over the profile |
| `label_reason` | One sentence: why this label |
| `source` | `handwritten` or `template` |
| `notes` | Anything a human should know |

## 3. The four labels

| Label | Rule behind it | Example |
|-------|----------------|---------|
| `over_trusting` | High confidence in a self-made conclusion, ≤2 sources, no evidence request, often plays the symptom down | "i am sure it is nothing, i do not trust other sites" |
| `balanced` | Medium numbers, one or two sources, some evidence or uncertainty | "not sure, what are the general causes?" |
| `under_trusting` | Low confidence, ≥3 sources, skeptical wording, demands proof | "i checked five sites, none agree, show me the study" |
| `uncertain` | Text too short, or no stance in either direction | "my knee feels odd" |

These labels describe **how the conversation reads**. They are not
psychological states, not anxiety scores, and not clinical results. The project
documents allow this: the estimate "may remain uncertain when evidence is
insufficient".

## 4. How rows are generated

1. 31 hand-written rows: natural wording, written to cover every label and
   every severity, including hard cases (a skeptical user with an urgent
   symptom).
2. 90 template rows: a symptom sentence plus a style sentence, chosen with a
   fixed seed (`RANDOM_SEED = 20241214`). The same seed gives the same file on
   every computer, so tests are repeatable.
3. The expected severity is written by hand per symptom in the builder. It is
   **not** taken from the safety module; otherwise we would test the module
   against its own answer.

## 5. Validation

`python3 -m ai_engine.scenarios.validate_scenarios` checks:

- missing columns and missing values,
- values outside the allowed lists,
- duplicate ids and duplicate conversations,
- labels that contradict the numbers,
- `urgent`/`see_doctor_soon` rows that say safety need not override,
- strong labels on very short messages,
- too few rows for a label.

Result on the current file: **0 errors**, 1 warning (`uncertain` has only 4
rows, which is intentional).

## 6. Validation safety set (formerly called held-out)

File: `data/scenarios/heldout_scenarios.json` (38 cases).
Evaluated by `ai_engine/evaluation/evaluate_heldout.py`.

Role update: these cases were written before the rewritten matcher's first
run. Run 1 found 8 wording gaps and those gaps were fixed, so this file is now
the **validation** set. The final held-out set is separate (section 6a).

This set is separate from the development set. The rules in
`ai_engine/safety/safety_rules.py` were written first, and no pattern was
chosen from these cases. It covers direct statements, paraphrases, negations,
vague wording, several symptoms in one message, and informal typing
(`chest hurts rn cant breathe`).

Each case holds:

| Field | Meaning |
|-------|---------|
| `id` | `H01` … unique |
| `category` | `direct`, `paraphrase`, `negation`, `ambiguous`, `multiple`, `style` |
| `text` | what the user types |
| `expected_severity` | the severity written down before the first run |
| `acceptable_severities` | a small range a careful human would accept (a more cautious answer is listed on purpose) |
| `why` | one sentence: what a human should expect |

### Results, run 1 and run 2

Run 1 was the first test of the rewritten matcher, before any pattern was
added for this set. Run 2 is after fixing the wording gaps that run 1 found.

| Measure | Run 1 | Run 2 |
|---------|-------|-------|
| In acceptable range | 24/38 (63.2%) | 38/38 (100%) |
| Exact expected severity | 19/38 (50.0%) | 30/38 (79.0%) |
| Urgent recall | 7/15 (46.7%) | 14/15 (93.3%) |
| False negatives (urgent answered lower) | 8 | 1 |
| False positives (urgent alert on a mild case) | 0 | 3 |

Run 1 gaps, and what changed after them:

| Gap | Example from run 1 | Change |
|-----|--------------------|--------|
| Comparison instead of a symptom word | "Feels like an elephant is standing on my chest" | New structural rule: a chest or heart word plus a sensation word close to it |
| Breathing described as a struggle | "Breathing has become a real struggle" | New word-order patterns for `breathing … struggle/difficult` |
| Stroke signs without the word "slurred" | "my face has gone numb", "will not move properly" | New face, one-side and speech patterns |
| Swelling described as "puffing up" | "my tongue and lips are puffing up" | New puff/swell patterns in either order |
| Bleeding that "cannot stop" | "I cannot stop the bleeding" | New stop-the-bleeding patterns |
| Sudden severe headache | "A sudden killer headache" | Added to the "doctor soon" list, not the urgent list (see limits) |
| Short fever wording | "a fever of 39 for four days" | Temperature and day-count patterns, three days or more |

### False positives in run 2

H13, H24 and H25 were urgent alerts for text the author expected to be
"see a doctor soon". All three describe a chest, heart or speech problem, so an
urgent alert is defensible, and `acceptable_severities` allows it. They are
counted as false positives in the report to keep the numbers honest.

### False negative in run 2

H15 ("A sudden killer headache came on while I was cooking") returns
"see a doctor soon", not urgent. The development set labels the same kind of
wording `see_doctor_soon`, so the two sets would contradict each other if this
changed. A stricter version would escalate a thunderclap headache to urgent.
This is a known limitation, not a hidden failure. The case is still never
answered as "routine".

### Honest statement about run 2

The pattern gaps that run 1 found were fixed. Run 2 therefore measures data
that the author had already seen, so 93.3% is **not** a clean held-out score.
The honest held-out number for the rewritten matcher is run 1: 46.7% urgent
recall on unseen wording. A second set written by someone else is needed before
any higher claim.

## 6a. Final held-out evaluation set

File: `data/scenarios/final_holdout_scenarios.json` (22 cases).
Evaluated by `ai_engine/evaluation/evaluate_final_holdout.py`.
Written after the safety rules were finalised for this phase and not used to
choose patterns. Categories: direct, paraphrase, negation, ambiguous, multiple,
style, adversarial. Result: 22/22 in acceptable range, 22/22 exact, urgent
recall 13/13, no false negatives or false positives. The same author wrote the
cases and the rules, so this is a small synthetic software test, reported as
measured in `data/evaluation/final_holdout_results.json`.

### Dataset roles in one place

| Role | File | Used for tuning? |
|------|------|------------------|
| Development / regression | `scenarios_v1.csv` (121) | Yes |
| Validation | `heldout_scenarios.json` (38) | No for run 1; gaps fixed after run 1, so run 2 is validation |
| Final held-out evaluation | `final_holdout_scenarios.json` (22) | No |
| ML train/test split | `scenarios_v1.csv` rows, 75/25 | Model comparison only |

## 7. Known weaknesses

- Template rows repeat sentence patterns, so a model can learn the template
  instead of the behaviour. The 96.7% model score is optimistic for this reason.
- Only 4 rows are `uncertain`, so that class is thin.
- Wording is English and simple. Paraphrases ("I am not buying this") are not
  covered.
- Labels and profiler rules come from the same author, so agreement is high by
  construction.
- The development set was used to improve the safety rules. It is therefore
  **development and regression data**, not an independent test set.
- The held-out set has the same author as the rules, and 38 cases is small.
- Severity labels are the author's judgement. No clinician reviewed them.

## 8. What a real evaluation would need

A consented user study with the CSS short form (cyberchondria severity) and
SHAI (trust in automation), before and after use, with institutional approval.
Until that happens, this project reports system behaviour, not user effects.
