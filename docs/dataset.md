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

## 6. Known weaknesses

- Template rows repeat sentence patterns, so a model can learn the template
  instead of the behaviour. The 96.7% model score is optimistic for this reason.
- Only 4 rows are `uncertain`, so that class is thin.
- Wording is English and simple. Paraphrases ("I am not buying this") are not
  covered.
- Labels and profiler rules come from the same author, so agreement is high by
  construction.
- The set was used to improve the safety phrase list. It is therefore
  **development and regression data**, not an independent test set.

## 7. What a real evaluation would need

A consented user study with the CSS short form (cyberchondria severity) and
SHAI (trust in automation), before and after use, with institutional approval.
Until that happens, this project reports system behaviour, not user effects.
