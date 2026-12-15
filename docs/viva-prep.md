# Viva preparation

Short answers to the questions an examiner is likely to ask. Each answer names
the file to open. Version 1.2, 15 December 2026.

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

Four places, in increasing complexity:

1. `ai_engine/nlp/signals.py` — span-based phrase extraction (seven signal
   families, overlaps counted once).
2. `ai_engine/trust_profiling/profiler.py` — a hand-written scoring rule set with
   an abstain option ("uncertain"), rule confidence, changing-pattern flag and
   per-signal reasons.
3. `ai_engine/trust_profiling/ml_model.py` — TF-IDF word weights plus logistic
   regression, trained on the synthetic scenarios, with a holdout score and a
   list of its limits.
4. `ai_engine/response_engine/llm_client.py` — optional, guarded LLM that can
   only reword the style paragraph. Off by default, server-side only, with a
   template fallback.

No deep learning, because there is no labelled real data, and because the
requirements ask for explainable output first.

## 4. Why is the profiler rule-based and not a model?

- There is no real labelled data to train on.
- A rule can be read and argued with in one sentence.
- The profile is a cautious, tentative estimate that may stay uncertain. A small
  rule set with an abstain state matches that.
- A trained model is still present, side by side, and is labelled as trained on
  synthetic data.

## 5. How do you stop the profile from weakening safety?

Three layers of defence, all in code:

1. `safety_rules.check_symptoms()` runs inside `response_engine.generate_reply()`,
   so every reply is built from its result.
2. The safety message is a constant in `SAFETY_MESSAGES` and is placed first.
3. For `urgent`, the engine returns early: no general causes list and no style
   paragraph. Tests include `test_urgent_message_overrides_everything` in
   `tests/test_api.py` and the tests in `tests/test_response_engine.py` that
   prove profile changes cannot remove or weaken safety text.

The optional LLM may only supply a style paragraph, and rejected text (a
diagnosis, a medicine, a promise of safety, safety-alert wording) is thrown
away. `safety.safety_rules` has no import of the LLM at all. Urgent messages
never call the LLM path.

## 6. What are the safety layer's limits?

The matcher handles paraphrases, clause-level negation and doubt, common typos,
long messages and multiple symptoms. It can still miss unusual wording, can fire
on a phrase used in another sense, and negation is scoped to one clause.

Measured behaviour:

- Development set (121 cases, tuned): 121/121 agreement, 23/23 urgent, 69/69
  override cases.
- Validation set (38 cases): run 1 on unseen wording had 46.7% urgent recall
  (7/15). After fixing the gaps it found, run 2 had 14/15 (93.3%). Run 2 is
  validation data, not untouched held-out data.
- Final held-out set (22 fresh cases written after rules were finalised): 22/22
  acceptable, 22/22 exact, 13/13 urgent, no false negatives or positives. Small
  and written by the same author, so it is a software test, not clinical proof.

A denied warning sign returns "see a doctor soon" with a clarification, never a
silent "routine".

## 7. How do you know the numbers are not fake?

Every number is produced by a script in this repository, and each file says what
it measured:

- `ai_engine/evaluation/evaluate.py` -> `data/evaluation/evaluation_results.json`
- `ai_engine/evaluation/evaluate_heldout.py` -> `heldout_results.json`
- `ai_engine/evaluation/evaluate_final_holdout.py` -> `final_holdout_results.json`
- `ai_engine/evaluation/evaluate_system.py` -> `system_evaluation.json`
- `ai_engine/trust_profiling/ml_model.py` -> `ml_report.json`

All files are committed, and the evaluation page reads them and nothing else.

## 8. How does the adaptive response differ from the static baseline?

The static baseline uses the same safety layer and the same general health text,
and ignores the profile. So any difference comes from adaptation. On our data,
safety and consistency are identical, and the adaptive system has 5 distinct
reply styles vs 1 for static. Profile changes never remove safety text. That is
the honest result: adaptation changes the explanation, not the safety outcome.
See `evaluate_system.py`.

## 9. What does the optional LLM do, and why is it safe?

`llm_client.py` supports Ollama and OpenAI-compatible endpoints. It is disabled
by default. Settings come from server-side environment variables
(`TRUSTCHECK_LLM_PROVIDER`, `TRUSTCHECK_LLM_MODEL`, `TRUSTCHECK_LLM_BASE_URL`,
`TRUSTCHECK_LLM_API_KEY`, timeout). It has an in-memory cache, a timeout, and a
filter that rejects diagnoses, medicines, safety promises and safety text. Any
error or rejected output falls back to the template. Tests cover the filter,
providers, timeout fallback and cache. No API key is ever sent to the browser.

## 10. What does the database store, and what about privacy?

Six tables: `users`, `consents`, `conversations`, `messages`,
`profile_snapshots`, `safety_events`. Passwords are PBKDF2-SHA256 hashes. The
session is HMAC-signed and HttpOnly, with a Secure option. Consent is granular
and revocable; safety runs even when analysis and history are off. Deleting the
account cascades to every row. `PRAGMA foreign_keys=ON`, composite indexes on
lookup paths. SQLite is the default; PostgreSQL is optional through
`TRUSTCHECK_DATABASE_URL`. No real medical records, no exact age.

## 11. What security hardening was added?

- Security headers and CSP.
- Origin check on state-changing API requests.
- 1 MB request body limit.
- In-process sliding-window rate limits on login/register and chat.
- Generic 500 errors (details stay in logs).
- PBKDF2 password hashes, signed session expiry, tamper checks.
- Ownership checks so one user cannot read or delete another user's data.
- Login errors do not reveal whether an email exists.
- Tests: `tests/test_security.py`.

Limits: rate limiting is per process, so multiple workers need a shared store
(such as Redis) for a public deployment. HTTPS must be terminated by a reverse
proxy.

## 12. What would you do with three more months?

1. A truly independent held-out set written by another person, and clinician
   review of warning signs and severities.
2. Run a consented study with CSS-SF and SHAI, if the institution approves it.
3. Add per-user long-term profile memory with an explicit consent flag.
4. Shared rate limiting, production PostgreSQL tuning and monitored deployment.

## 13. Files to have open during the viva

- `ai_engine/safety/safety_rules.py` — the safety layer.
- `ai_engine/trust_profiling/profiler.py` — the profile and its reasons.
- `ai_engine/response_engine/response_engine.py` — safety first, then style.
- `backend/services.py` — how one message moves through the system.
- `ai_engine/evaluation/evaluate_system.py` — adaptive vs static checks.
- `data/evaluation/system_evaluation.json`, `final_holdout_results.json` — the
  measured numbers.
- `docs/diagrams.md` — architecture, use-case, DFD, ER and sequence diagrams.
