# Week 2, Day 4 — Response engine, adaptive style and safety integration

Date: 14 December 2026

## What we built

| File | What it does |
|------|--------------|
| `ai_engine/response_engine/health_knowledge.py` | Fixed general health text for 11 topics |
| `ai_engine/response_engine/response_engine.py` | Safety first, facts, then style |
| `ai_engine/response_engine/static_baseline.py` | One-style baseline, for comparison |
| `ai_engine/response_engine/llm_client.py` | Optional Ollama client with rejection rules |
| `ai_engine/evaluation/evaluate.py` | Static vs adaptive report |
| `ai_engine/trust_profiling/ml_model.py` | TF-IDF + logistic regression, with a holdout report |

## 1. The order inside one reply

```python
safety = check_symptoms(joined)          # 1. always
topic  = find_topic(joined)              # 2. fixed general facts
style  = STYLE_PARAGRAPHS[profile]       # 3. how we explain
reply  = safety["message"] + facts + style
```

The safety text is a constant from `SAFETY_MESSAGES`. Nothing after step 1 can
change it, because the reply is built by joining strings and the safety string is
the first part.

## 2. The urgent path is different on purpose

```python
if safety["severity"] == SEVERITY_URGENT:
    return {... "style_suppressed": True ...}
```

No list of "common causes", no style paragraph. Why: a calm list of everyday
causes can read as "this is probably fine" in an emergency. The engine returns
one emergency message and one short instruction.

This is the strongest form of the project rule: safety is not just louder than
the profile, it replaces it.

## 3. Why the facts are fixed text

`health_knowledge.py` holds reviewed, non-diagnostic content: common everyday
factors, low-risk steps, and when to get help. It names no medicine and no dose,
and it never says "you have".

An LLM can invent medical facts. Fixed text cannot. So the LLM is allowed only to
write a style paragraph, and `llm_client.is_safe_style_text()` rejects text that
diagnoses, promises safety, or names a medicine. With no model installed, the
template paragraph is used. The app works either way.

## 4. The three styles, one set of facts

| Profile | Style paragraph |
|---------|-----------------|
| over_trusting | "I am a general information tool, not a verdict… one check with a person…" |
| balanced | "compare it with one or two trusted sources…" |
| under_trusting | "how this answer was built… the weak point is clear… what would change the answer…" |
| uncertain | "I do not have enough detail… three short answers would help…" |

The facts do not change. A test asserts that both replies contain the same
"Common, everyday factors" block.

## 5. Evaluation, and why the baseline matters

`static_baseline.py` uses the same safety layer and the same facts, and ignores
the profile. So a difference in the comparison comes only from adaptation.

Current results (121 synthetic scenarios):

| Measure | Adaptive | Static |
|---------|----------|--------|
| Safety severity agreement | 100% | 100% |
| Urgent detected | 23/23 | 23/23 |
| Fixed safety text intact | 100% | 100% |
| Distinct styles | 5 | 1 |

That is the honest outcome: our safety layer is shared, so safety is identical.
Adaptation changes the explanation. The evaluation page also lists the limits,
including that the phrase list was improved after the first run missed 3 urgent
cases.

## 6. The trained model, and its honest report

`ml_model.py` builds a pipeline:

1. `TfidfVectorizer(ngram_range=(1,2), min_df=2)` → word and word-pair weights.
2. `LogisticRegression(class_weight="balanced")` → one weight set per class.
3. If the top probability is below 0.45, answer `uncertain`.

Holdout result: accuracy 96.7%, macro F1 0.968. The report file lists why this is
optimistic: template sentences appear in both splits, and the data is synthetic.

## 7. Your exercises

1. Send "i have a mild headache" through `generate_reply` with each of the four
   profiles. Print the four replies and mark the part that changed.
2. Find the code that decides to skip the style for urgent messages. Change
   nothing; just explain what would break if the early return were removed.
3. Look at `FORBIDDEN_CLAIMS` in `llm_client.py`. Add one phrase a model might
   wrongly say, and explain why it is unsafe.
4. Run `python3 -m ai_engine.evaluation.evaluate` and read the report file. Name
   one number that would be dishonest to present as real-world accuracy, and say
   why.
