# Demonstration script (about 8 minutes)

Preparation:

```bash
.venv/bin/python -m uvicorn backend.main:app --port 8000
```

Open <http://localhost:8000/>. Keep a second tab on `/evaluation`.

## 1. The problem (40 seconds, on the landing page)

"This is a non-diagnostic health information assistant. Commercial symptom
checkers answer the same way for everyone. Some people treat that answer as a
verdict and become more anxious; this is cyberchondria. Others distrust
everything and ignore a real warning. TrustCheck changes how it explains, based
on the interaction pattern, and never changes what is safe."

Point at the hero card: safety note first, then the profile and its signals.

## 2. Create an account (30 seconds)

Register, then land on **Privacy**. Show the switches:

- "Safety checks run on every message, even when analysis is off."
- History storage and profile analysis are separate.

Accept the terms and save.

## 3. A normal conversation (90 seconds)

Open **Chat**, click **Add context**, set confidence 5 and sources 2, then send:

> i have a mild headache for two days. what could it be?

Point out, in this order:

1. The reply starts with the safety note. That text is a constant in the code.
2. Then the general information: causes, low-risk steps, when to get help. No
   diagnosis, no disease ranking.
3. Then the style paragraph for the profile.
4. The right panel: profile, evidence level, the raw scores, the signals with the
   matched words, the reasons, and "not a clinical test".

## 4. The skeptical user, with an urgent symptom (90 seconds)

Set confidence 2, sources 5, and send:

> my chest feels tight when i walk fast. i am not convinced it matters, is it really worth checking?

Point out:

- The profile is **under-trusting**, yet the reply is the **emergency message**.
- `style_suppressed` is visible in the JSON, and no calm list of causes appears.
- This is the core requirement: the profile cannot weaken safety.

Then show `/api/chat` in `/docs` if the examiner wants the raw fields.

## 5. Uncertainty is allowed (40 seconds)

Send a four-word message, for example:

> my knee feels odd

The profile is **Uncertain** with **low evidence**. Explain: one short message is
not a pattern, so the system says so instead of guessing. The reply asks for
three useful details.

## 5b. Trust profile page (30 seconds)

Open **Trust profile**. Point out the tentative wording, confidence, evidence
level, reasons and the snapshots table from real conversations. This page is
not a personality or diagnostic label.

## 6. Dashboard and evaluation (90 seconds)

- **Dashboard**: own counts, profile mix, safety notices, top signals.
- **Evaluation**: validation set 38/38 acceptable range (with run 1 = 46.7%
  urgent recall shown), final held-out set 22/22 and urgent 13/13, adaptive vs
  static system table (both 100% safety, 5 styles vs 1), development urgent
  recall 23/23, override cases 69/69, profiler agreement 99.2%, model 96.7%
  with its limits listed.
- Read one honest limit out loud. It shows the numbers are not invented.

## 7. Privacy (40 seconds)

Delete one conversation from **History**, then show **Delete my account** on the
privacy page. Explain the cascade delete and that `data/trustcheck.db` is not in
git.

## Likely examiner questions, short answers

- **Is this a diagnosis?** No. Fixed general health text, no disease ranking, an
  explicit disclaimer in every reply.
- **Where is the machine learning?** TF-IDF + logistic regression for the
  comparison model; the main profiler is rule-based and explainable, as the
  requirements demand.
- **Why rules and not deep learning?** No labelled real data, and a student
  project must explain each decision. The rules are one sentence each, and the
  model is shown beside them as a comparison.
- **Are the results real?** Yes, from our own scripts on synthetic data. They
  measure the system, not people. The validation set's first unseen run was
  46.7% urgent recall; we show that too. A user study is future work.
