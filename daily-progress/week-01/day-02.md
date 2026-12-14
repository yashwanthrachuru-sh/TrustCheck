# Day 2 — Requirements, architecture and the safety module

Date: 14 December 2026 (second session)

## What I read

| Document | What it gave us |
|----------|-----------------|
| `docs/source/trustcheck-abstract.docx` | The official title, the purpose, the signals, the evaluation idea |
| `docs/source/capstone_idea.pdf` | The research gap, the Construct → Observation → Model → Interpretation → Action framing, the weak signals, the instruments |

Both are copied into `docs/source/`, so the repository holds its own source of
truth.

## Key points I took from the documents

1. The title is fixed: **TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated
   Health Symptom Assistant**.
2. The aim is **appropriate trust**, not more trust.
3. The profile is a **rule-based** estimate, refined turn by turn. It is not a
   trained model, and we must not call it one.
4. The explanation must use "why" style reasoning, show uncertainty, and must
   never list an unranked set of frightening diseases.
5. **Safety always wins** over personalization.
6. Evaluation compares a static chatbot with the adaptive one, on the same
   simulated scenarios, using real instruments (CSS short form, SHAI).

## What I built

### 1. Requirement notes

`docs/requirements-extracted.md` — 15 numbered requirements (R1 to R15), each
traced to a document. Anything not in the documents is marked **[extended]** and
needs your approval.

### 2. Architecture plan

`docs/architecture.md` — request flow, module table, database tables, the
version 0 trust profile, and the honest limits to write in the report.

The most important line in it:

```
safety check  ->  trust profile (explanation style only)
```

### 3. Safety module: `ai_engine/safety/safety_rules.py`

This is the first real piece of the application. It is small on purpose.

**Why it comes first:** requirement R6 says safety is above personalization.
If we build the chat first, safety becomes an add-on. If we build safety first,
the rest of the app has to fit around it.

**How it works, step by step:**

1. `normalize(text)` — lowers the case and squashes spaces, so `"CHEST  PAIN"`
   becomes `"chest pain"`.
2. `find_phrases(text, phrases)` — returns every phrase from a list that is
   inside the user's text.
3. `check_symptoms(text)` — checks the urgent list first, then the soon list,
   then falls back to routine.

**The three severities:**

| Severity | Meaning | Example input |
|----------|---------|---------------|
| `urgent` | Possible emergency. Get help now | "chest pain and I cannot breathe" |
| `see_doctor_soon` | A doctor should look at it soon | "there is blood in my stool" |
| `routine` | No concerning phrase found | "mild headache after work" |

**Why the message is a constant:** the message comes from `SAFETY_MESSAGES`.
The profile and any LLM may add words, but they may not edit this text.
That is how "safety cannot be weakened" becomes a fact in the code, not a wish.

### 4. Tests: `tests/test_safety_rules.py`

20 checks, plain `assert` plus a small `check()` helper. No pytest install yet.

```bash
python3 tests/test_safety_rules.py
```

Result today: **all 20 checks passed**. The checks include case handling,
extra spaces, empty input, fixed message text, and the rule "never say
*you have*".

## Ideas you should understand before Week 2

- **Rule-based vs learned.** A rule is written by a person. A model is fitted to
  data. We start with rules because we have no labelled data yet, and because
  rules can be explained in one sentence each.
- **False negative** = a real problem the rule misses. Dangerous.
- **False positive** = a warning when nothing is wrong. Annoying, and it feeds
  anxiety. Both matter here.

## Your exercises

1. Read `ai_engine/safety/safety_rules.py` and write down, in your own words,
   what `normalize()` does and why it exists.
2. Add a phrase `"cannot feel my legs"` to the urgent list. Run the test file
   again and confirm nothing breaks.
3. Write a test of your own: the input `"I have a fever for more than 4 days"`
   must give `see_doctor_soon`. Add it to the test file.
4. Find one **false positive** in the current word list. Explain what sentence
   would trigger it wrongly.
5. Write one sentence for the report on why the safety message must be fixed.

## Pending

- Push this work to `https://github.com/yashwanthrachuru-sh/TrustCheck`.
  Blocked: this computer is logged in to GitHub as a different account.
- Your answers to the 3 open questions in `docs/requirements-extracted.md`
  section 7.
- Week 2: the scenario set and the synthetic dataset.
