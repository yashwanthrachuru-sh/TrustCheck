# Final presentation structure (about 12 slides / 10 minutes)

Use the running app for the demo and `docs/screenshots/` as backup if the
network or laptop fails.

## Slide 1 — Title
TRUSTCHECK: A Cyberchondria-Aware, Trust-Calibrated Health Symptom Assistant.
Your name, guide, department, year.

## Slide 2 — Problem
- Symptom checkers give one fixed style to every user.
- Cyberchondria: anxiety grows with trust in the tool.
- Opposite risk: distrust everything and ignore a real warning.
- Goal: adapt **how** we explain, never **what** is safe.

## Slide 3 — Objectives
1. Deterministic safety engine that always overrides.
2. Explainable, tentative interaction-profile estimate.
3. Adaptive explanation styles with identical safety and facts.
4. Consent, privacy and deletion controls.
5. Reproducible evaluation on synthetic data.
6. Full-stack working application.

## Slide 4 — System architecture
Use the architecture diagram from `docs/diagrams.md`.
Mention: React -> FastAPI -> services -> safety/profiler/ML/response -> SQLite.

## Slide 5 — Safety first
- Fixed rule engine, no ML.
- Paraphrase patterns, negation/doubt clauses, typo handling, danger pairs.
- Fixed messages; urgent pauses style and general causes list.
- Denial never gives silent "routine".
- Show examples: chest pain vs "not sure chest pain" vs "no chest pain".

## Slide 6 — Trust profiling (tentative estimate)
- 7 interaction signals + optional numbers.
- Hand-written scoring with uncertain/abstain state.
- Confidence, changing-pattern flag, contradiction handling.
- Shows reasons, matched words, method and disclaimer.
- Not a diagnosis or fixed personality label.

## Slide 7 — Adaptive response and optional LLM
- Three styles + uncertain plus safety override.
- Same safety text and general facts in every style.
- Optional Ollama / OpenAI-compatible style paragraph with timeout,
  guardrail filter and template fallback.
- Structured reply sections for the API.

## Slide 8 — Live demonstration / screenshots
1. Register and consent.
2. Routine chat and profile panel.
3. Skeptical profile with urgent chest symptom -> emergency message.
4. Short message -> uncertain with low evidence.
5. Dashboard, trust profile, history, privacy deletion.
6. Evaluation dashboard.

## Slide 9 — Evaluation
Table of actual numbers:

- Development set: 121 scenarios, 121/121 safety agreement, 23/23 urgent,
  69/69 override cases, fixed safety text 100%.
- Validation set: 38 cases, 38/38 acceptable range, 93.3% urgent recall
  (run 2 after run-1 fixes; run 1 was 46.7%).
- Final held-out set: 22 fresh cases, 22/22 acceptable range, 13/13 urgent.
- System checks: response consistency 100%, profile stability 100%,
  explainability 100%, uncertainty communication 100%, safety preservation 100%.
- Profiler agreement 99.2% (rule consistency, not accuracy).
- Model 96.7% accuracy / 0.968 macro F1 (synthetic templates, optimistic).

Say clearly: these are software results on synthetic data, not clinical results.

## Slide 10 — Security and privacy
- PBKDF2-SHA256 passwords, HMAC HttpOnly cookie, Secure flag option.
- Consent switches; safety runs even when analysis is off.
- Cascade delete for conversation/account.
- Rate limiting, CSP/security headers, Origin check, request size limit.
- SQLAlchemy ORM (no SQL injection), React escaping (no raw HTML injection).
- Deployed with secret environment variable and HTTPS checklist.

## Slide 11 — Limitations
- Pattern matching can miss unseen wording; held-out first run showed 46.7%.
- Same author for rules and cases; no clinician review.
- ML model trained on synthetic templates.
- No user study (CSS-SF / SHAI future work).
- Rate limiter is in-memory; SQLite default for local only.

## Slide 12 — Conclusion and future work
- Delivered a working, safety-first, explainable full-stack application.
- Future: independent held-out set, clinician review, consented user study,
  shared rate limiting, PostgreSQL deployment, optional LLM orchestration.

## Backup Q&A
See `docs/viva-prep.md`.
