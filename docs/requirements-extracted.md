# Requirements taken from the project documents

Sources (copies in `docs/source/`):

1. `trustcheck-abstract.docx` — "TRUSTCHECK: A Cyberchondria Aware, Trust Calibrated
   Health Symptom Assistant", Abstract.
2. `capstone_idea.txt` — pitch document ("TrustCheck — A Cyberchondria-Aware,
   Trust-Calibrated Health Symptom Assistant").

This file lists only what the documents actually say. Whenever we add
something that is not in them, we mark it **[extended]** and you must approve it.

---

## 1. Title

> TRUSTCHECK: A CYBERCHONDRIA-AWARE, TRUST-CALIBRATED HEALTH SYMPTOM ASSISTANT

The title is fixed. Do not change it without your permission.

## 2. Core claim (from the abstract)

- TrustCheck is an AI-based, **non-diagnostic** health symptom assistant.
- The problem is not "AI is inaccurate". The problem is that **different users
  react to the same answer in very different ways**: some over-trust and become
  unnecessarily worried; others do not trust useful warnings.
- The goal is **appropriate trust**, not more trust.

## 3. What the system must do

| # | Requirement | Source |
|---|-------------|--------|
| R1 | Web-based conversational interface where the user describes symptoms | Abstract |
| R2 | With consent, analyse the conversation with NLP | Abstract |
| R3 | Detect: emotional changes, repeated questions, worried or catastrophic wording, uncertainty, other interaction patterns | Abstract |
| R4 | Estimate an **interaction profile**: over-trust / balanced trust / under-trust or skeptical tendency | Abstract |
| R5 | Adapt explanations to the profile: anxious or over-trusting user gets clearer reassurance, calm language and clear limits; skeptical user gets more detailed reasoning and evidence | Abstract, pitch |
| R6 | Safety is the highest priority. **Personalization never overrides safety** | Abstract, pitch |
| R7 | A fixed safety mechanism recommends professional medical care when a case looks concerning | Abstract |
| R8 | Explainability: "why"-style reasoning, explicit uncertainty display, and **no scary unranked list of possible diseases** | Pitch |
| R9 | Rule-based trust profiling first. Do not present rule-based output as a trained ML prediction | Pitch, master prompt |
| R10 | LLM may be used (API or local Ollama). If no LLM, a template fallback must work | Abstract |
| R11 | Simulated scenarios: common or benign, moderate, concerning | Abstract |
| R12 | Consent-based interaction data. Granular, explicit, revocable consent | Pitch |
| R13 | Evaluation: compare a **static symptom chatbot** with **adaptive TrustCheck** on the same scenarios | Abstract |
| R14 | Measure: user understanding, appropriate reliance, trust and anxiety change, repeated questioning, correct safety escalation | Abstract |
| R15 | Validated instruments: Cyberchondria Severity Scale (short form) and/or Short Health Anxiety Inventory. Never invent questionnaire results | Pitch |

## 4. Signals the pitch document allows

These are the observation signals. Some are optional and need consent.

| Signal | Status |
|--------|--------|
| Emotional or sentiment change across turns | Required |
| Repeated questions (text similarity) | Required |
| Worried or catastrophic wording, hedge words | Required |
| Uncertainty markers in the user's text | Required |
| Self-reported health status via a short consent pre-check | Optional, consent needed |
| Typing or response speed | Optional, consent needed |
| Age | **[weak]** only for explanation depth and numeracy |
| Gender | **[weak]** one small signal only, never deterministic, never a stereotype |

## 5. What the system must never do

- Never diagnose. Never say "you have X".
- Never claim to detect a psychological or medical condition.
- Never present an interaction profile as a clinical result.
- Never let an LLM weaken or remove a safety message.
- Never list diseases in a frightening unranked way.
- Never falsely reassure about a possibly serious symptom.
- Never store real medical records, and never collect data without consent.
- Never invent datasets, metrics or participant results.

## 6. Research gap the project answers

A 2021 Oxford study (cited in the pitch) found symptom checkers give "how"
explanations when people understand and trust "why" explanations better, and it
calls for explanations personalized to the user. A cyberchondria support app
exists, but it is a separate CBT-style app, not part of the symptom-checker
conversation. TrustCheck is the missing piece: a symptom checker that reads who
is asking, adapts its explanation, and measures decision quality, not just
"more trust".

## 7. Open questions for you (please answer)

1. Does the college require a specific citation format and a list of the 2021
   Oxford study plus the 2025-2026 cyberchondria prevalence source?
2. Will real participants be used, or only simulated scenarios? This changes the
   ethics approval and the evaluation chapter.
3. Which OS do you demo on (Windows or Linux Mint)? We will fix one demo script.
