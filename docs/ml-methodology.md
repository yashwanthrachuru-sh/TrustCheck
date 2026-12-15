# NLP and ML methodology

This document describes the methods actually implemented in `ai_engine/`. It
does not claim clinical validity. All data is synthetic.

## 1. Interaction signal extraction (`ai_engine/nlp/signals.py`)

Seven hand-written signal families are matched against normalised user text:

| Signal | Meaning | Example phrases |
|--------|---------|-----------------|
| `uncertainty` | Doubt about own explanation | "not sure", "maybe", "might be" |
| `catastrophic_wording` | Severe words for a symptom | "cancer", "heart attack", "fatal" |
| `evidence_request` | Asks for proof or sources | "source", "study", "evidence" |
| `skepticism` | Distrusts the answer or tool | "do not trust", "not convinced" |
| `reassurance_seeking` | Asks to be told they are safe | "is it serious", "am i okay" |
| `minimising` | Plays the symptom down | "nothing serious", "will pass" |
| `authority_deference` | Treats the tool as an authority | "you know best", "whatever you say" |

Implementation notes:

- Text is lower-cased and whitespace-normalised using the same `normalize()`
  function as the safety layer.
- Matching is span-based. Overlapping phrases in one category (for example
  `source` inside `sources`) are counted once. The longest phrase wins at the
  same position.
- Repeated phrases across turns are counted each time, but the matched-phrase
  list shows each distinct phrase once for readability.
- The extractor returns counts, matched phrases, total hits, word count and
  message count.

## 2. Rule-based trust profiler (`ai_engine/trust_profiling/profiler.py`)

### Scores

Each signal or optional number adds or subtracts integer points:

| Evidence | Points |
|----------|--------|
| confidence >= 8 | +2 over (+1 more if >= 9) |
| sources <= 1 | +2 over (+1 more if 0); -2 under |
| sources >= 4 | -2 over |
| sources >= 3 | +2 under (+1 more if >= 5) |
| minimizing wording | +2 over, -1 under |
| authority deference | +2 over |
| asks_for_source = no | +1 over |
| asks_for_source = yes with sources >= 3 | +1 under |
| catastrophic wording with confidence >= 7 | +1 over |
| reassurance asks >= 2 | +1 over |
| skepticism | +3 under, -2 over |
| evidence request | +1 under |
| confidence <= 4 | +2 under |
| confidence >= 7 | -2 under |

Numbers that are missing add no points. They are never guessed.

### Decision rules

- `over_trusting`: over >= 5 and (over - under) >= 3.
- `under_trusting`: under >= 5 and (under - over) >= 3.
- `uncertain`: very short text (under 6 words), both sides strong, a
  contradiction (both sides >= 3 with gap < 3), no clear stance, or a single
  short turn with no optional numbers.
- `balanced`: otherwise.

### Confidence, trajectory and contradictions

- `confidence` is a transparent rule-based value in [0, 1], not a learned
  probability. It grows with the score margin, the number of independent signal
  families, optional numbers, word count and multiple turns. It falls for
  contradictions and changing patterns.
- `trajectory` is `single_turn`, `stable` or `changing`. If earlier and later
  turns point in opposite directions, the result says `changing`, lowers
  confidence and caps evidence at moderate.
- Contradictory signals are kept as `uncertain` with a reason instead of being
  forced into a label.
- Every result includes `reasons`, `method` and `disclaimer`. The UI shows the
  profile as a tentative communication preference estimate, not a diagnosis or
  fixed personality label.

## 3. Trained comparison model (`ai_engine/trust_profiling/ml_model.py`)

- **Features:** TF-IDF over the joined two-turn text, lower-cased, unigrams and
  bigrams (`ngram_range=(1, 2)`), `min_df=2`, `sublinear_tf=True`.
- **Classifier:** logistic regression, `max_iter=1000`,
  `class_weight="balanced"`, `random_state=42`.
- **Classes learned:** `balanced`, `over_trusting`, `under_trusting`.
  `uncertain` is returned when the top probability is below 0.45.
- **Evaluation split:** 75% train / 25% test, stratified, random state 42.
- **Reported result:** accuracy 96.7%, macro F1 0.968 on 121 synthetic rows
  (87 train, 30 test).

Limits: the template rows share sentence patterns between train and test, so the
score is optimistic. It measures whether the pipeline learns our templates, not
whether it works on real people. The rule profiler is the primary method in the
app; this model is a clearly labelled comparison.

## 4. Safety engine (summary; full detail in `docs/safety.md`)

- Deterministic concept patterns, not machine learning.
- Clause-level negation and doubt handling.
- Structural chest-sensation rule and danger pairs.
- Common typo normalisation for safety-critical words.
- A denied urgent sign returns `see_doctor_soon` with a clarification, never
  silent `routine`.
- Fixed safety messages cannot be changed by profile, style or the optional LLM.

## 5. Adaptive response engine (`ai_engine/response_engine/`)

The reply always contains, in order:

1. Fixed safety message for the selected severity.
2. General health information for the matched topic (skipped for urgent).
3. A style paragraph for the interaction profile (skipped for urgent).
4. An explicit next step for `see_doctor_soon`, and a clarification note for
   denied or vague warning signs.

The structured reply also exposes `sections` (`safety`, `facts`, `style`,
`next_step`, `note`) for the API and tests.

Optional LLM (`llm_client.py`): disabled by default. It can only supply the style
paragraph. It supports Ollama and OpenAI-compatible endpoints, reads all secrets
from server-side environment variables, has a configurable timeout, caches
answers in memory, and rejects output that contains a diagnosis, medicine dose,
safety promise or safety-alert text. Any error falls back to the template.

## 6. Evaluation datasets and metrics

| Dataset | File | Role |
|---------|------|------|
| Development / tuning | `data/scenarios/scenarios_v1.csv` (121) | Rules and profiler were adjusted on this set. Used for regression and comparison. |
| Validation | `data/scenarios/heldout_scenarios.json` (38) | Written before the matcher rewrite; run 1 gaps were fixed, so it is now validation data. |
| Final held-out evaluation | `data/scenarios/final_holdout_scenarios.json` (22) | Written after the rules were finalised for this phase and not used for tuning. |
| ML model report | `data/evaluation/ml_report.json` | Train/test split of the development set. |

Scripts and reports:

- `evaluate.py` -> `evaluation_results.json`: safety agreement, urgent recall,
  override cases, fixed safety text integrity, style adaptation, profiler
  agreement.
- `evaluate_heldout.py` -> `heldout_results.json`: validation set, with run-1
  and run-2 history documented.
- `evaluate_final_holdout.py` -> `final_holdout_results.json`: final held-out
  result.
- `evaluate_system.py` -> `system_evaluation.json`: response consistency,
  profile stability, explainability, uncertainty communication, safety text
  preservation, usefulness proxy, style adaptation.
- `ml_model.py` -> `ml_report.json`: accuracy, macro F1, per-class metrics.

No human study was run. No clinical effectiveness is claimed.
