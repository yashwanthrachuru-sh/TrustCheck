# Viva preparation

Short answers to the questions an examiner is likely to ask. Each answer names
the file to open.

## 1. What is the project about, in one minute?

"TrustCheck is a health information assistant that does not diagnose. Its
problem is trust: some users over-trust an online answer, others distrust
everything. With consent, the system estimates the interaction pattern from the
conversation and the optional numbers, shows the signals it used, and changes how
it explains. Safety is a separate rule-based engine that runs first and cannot be
weakened by the profile."

## 2. What is cyberchondria, and how is it measured?

Cyberchondria is health anxiety made worse by online searching. It is measured
with a questionnaire, the CSS short form (Cyberchondria Severity Scale), and
trust in automation is measured with SHAI. This project has **not** collected
those scores from people; it uses them only as the instrument for a future
consented study. No invented numbers are reported.

## 3. Where is the AI?

Three places, in increasing complexity:

1. `ai_engine/nlp/signals.py` — phrase-based signal extraction (seven signal
   families).
2. `ai_engine/trust_profiling/profiler.py` — a hand-written scoring rule set with
   an abstain option ("uncertain") and per-signal reasons.
3. `ai_engine/trust_profiling/ml_model.py` — TF-IDF word weights plus logistic
   regression, trained on the synthetic scenarios, with a holdout score and a
   list of its limits.

No deep learning, because there is no labelled real data, and because the
requirements ask for explainable output first.

## 4. Why is the profiler rule-based and not a model?

- There is no real labelled data to train on.
- A rule can be read and argued with in one sentence.
- The project document says the profile is a cautious estimate that may stay
  uncertain. A small rule set with an abstain state matches that.
- A trained model is still present, side by side, and is labelled as trained on
  synthetic data.

## 5. How do you stop the profile from weakening safety?

Three layers of defence, all in code:

1. `safety_rules.check_symptoms()` runs inside `response_engine.generate_reply()`,
   so every reply is built from its result.
2. The safety message is a constant in `SAFETY_MESSAGES` and is placed first.
3. For `urgent`, the engine returns early: no general causes list and no style
   paragraph. Test: `test_urgent_message_overrides_everything` in
   `tests/test_api.py`.

The optional LLM may only supply a style paragraph, and rejected text (a
diagnosis, a medicine, a promise of safety) is thrown away.
`safety.safety_rules` has no import of the LLM at all.

## 6. What are the safety layer's limits?

Phrase matching misses paraphrases, can fire on a phrase used in another sense,
and does not handle negation ("no chest pain" can still fire). Measured
behaviour: 23/23 urgent cases on our 121 synthetic scenarios — but the phrase
list was extended after the first run missed 3, so that number is on data we
tuned against. On the dashboard, `/evaluation` shows this limit in writing.

## 7. How do you know the numbers are not fake?

Every number is produced by a script in this repository, and each file says what
it measured:

- `ai_engine/evaluation/evaluate.py` → `data/evaluation/evaluation_results.json`
- `ai_engine/trust_profiling/ml_model.py` → `data/evaluation/ml_report.json`

Both files are committed, and the evaluation page reads them and nothing else.

## 8. What does the database store, and what about privacy?

Six tables: `users`, `consents`, `conversations`, `messages`,
`profile_snapshots`, `safety_events`. Passwords are PBKDF2-SHA256 hashes. The
session is HMAC-signed and HttpOnly. Consent is granular and revocable. Deleting
the account cascades to every row. No real medical records, no exact age, no
name requirement.

## 9. Why is the baseline needed?

A comparison must change one thing only. The static baseline uses the same
safety layer and the same health text, and ignores the profile. So any
difference comes from adaptation. On our data, safety is identical and only the
number of reply styles differs (5 vs 1). That is the honest result: adaptation
changes the explanation, not the safety outcome.

## 10. What would you do with three more months?

1. Expand scenarios with paraphrases, indirect wording and negation, and measure
   the safety layer on a held-out set that we did not tune against.
2. Run a consented study with CSS-SF and SHAI, if the institution approves it.
3. Add per-user long-term profile memory with an explicit consent flag.
4. Move to Postgres, add rate limiting and HTTPS for a public deployment.

## 11. Files to have open during the viva

- `ai_engine/safety/safety_rules.py` — the safety layer.
- `ai_engine/trust_profiling/profiler.py` — the profile and its reasons.
- `ai_engine/response_engine/response_engine.py` — safety first, then style.
- `backend/services.py` — how one message moves through the system.
- `data/evaluation/evaluation_results.json` — the measured numbers.
