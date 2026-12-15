# Week 2, Day 7 — Advanced AI, security, evaluation and final deliverables

## Done today

| Area | What changed |
|------|--------------|
| Trust profiling | Span-based signal counting (no double count), rule confidence, trajectory (single/stable/changing), contradiction and short-turn handling, tentative wording. |
| Adaptive responses | Distinct styles for over-trusting, balanced, under-trusting and uncertain; structured sections in API; safety text and facts unchanged for every profile. |
| Optional LLM | `llm_client.py` supports Ollama and OpenAI-compatible providers, server-side env only, timeout, cache, output filter, template fallback. |
| Safety | Typo normalisation, new informal patterns, adversarial tests for misspellings, long messages, contradictions, multi-turn context and override attempts. |
| Security | Security headers/CSP, Origin check, 1 MB body limit, in-memory rate limits, generic 500 handler, secure cookie option, `tests/test_security.py`. |
| Database | Optional PostgreSQL URL, SQLite foreign keys on, composite indexes, paginated conversation list, `tests/test_database.py`. |
| UI | Toast notifications, skeleton loading, clearer trust-profile wording, evaluation page shows validation, final held-out and system metrics. |
| Evaluation | `evaluate_final_holdout.py` (22/22 acceptable, 13/13 urgent), `evaluate_system.py` (all rates 1.0, styles 5 vs 1). |
| Deployment | `.env.example`, `Procfile`, `docs/installation.md`, `docs/deployment.md`. |
| Documentation | `docs/diagrams.md`, `docs/ml-methodology.md`, `docs/testing-report.md`, `docs/presentation.md`, refreshed README, API, dataset, safety, UI, evaluation, viva and demo docs. |

## Verification

- `pytest -q`: **187 passed**, 1 warning.
- Dataset validation: 121 rows, 0 errors, 1 intentional warning.
- Validation set: 38/38 acceptable range (run 1 urgent recall 46.7%; run 2 93.3%).
- Final held-out set: 22/22 acceptable, 22/22 exact, 13/13 urgent.
- System checks: consistency, stability, explainability, uncertainty and safety
  preservation all 1.0; adaptive styles 5 vs static 1.
- Frontend production build: success.
- Headless Chrome journey + refreshed screenshots in `docs/screenshots/`.
- Working tree committed and pushed to `origin` (`TrustCheck`); remote history
  merged without deleting local commits.

## Honest notes

- All data is synthetic. No clinician review, no user study, no clinical claim.
- Final held-out set is small and written by the same author as the rules.
- Rate limits are per process; a public multi-worker deployment needs a shared
  rate limiter and HTTPS.
