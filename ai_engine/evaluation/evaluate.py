"""
Evaluation: static baseline vs adaptive TrustCheck, on the synthetic scenarios.

What this script measures (and what it cannot)
----------------------------------------------
It measures facts about our own system on our own synthetic data:

1. Safety severity agreement with the hand-written expected severity.
2. Safety recall on urgent cases: of the urgent scenarios, how many got the
   urgent message. This is the number that matters most.
3. False negatives: urgent cases that received a weaker message. Each one is
   listed by id, so the gap is visible instead of hidden.
4. Safety message integrity: the fixed safety text appears unchanged in 100%
   of replies, for every profile.
5. Style adaptation: the adaptive system uses a different style for each
   profile; the static baseline uses one style for all.
6. Trust-profile agreement between the rule profiler and the dataset labels.

What it does NOT measure: whether users feel better, trust the system more, or
whether the system is useful in real life. Those need a real evaluation with
consent, which we have not done. We write that in the report.

Run:
    python3 -m ai_engine.evaluation.evaluate
"""

import json
from pathlib import Path

import pandas as pd

from ai_engine.response_engine.response_engine import generate_reply
from ai_engine.response_engine.static_baseline import generate_static_reply
from ai_engine.safety.safety_rules import SAFETY_MESSAGES, SEVERITY_URGENT
from ai_engine.trust_profiling.profiler import profile_from_scenario

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = PROJECT_ROOT / "data" / "scenarios" / "scenarios_v1.csv"
RESULTS_PATH = PROJECT_ROOT / "data" / "evaluation" / "evaluation_results.json"


def _reply_and_profile(row) -> tuple[dict, dict]:
    texts = [str(row["user_text"]), str(row["followup_text"])]
    numbers = {
        "confidence_1_10": row["confidence_1_10"],
        "sources_checked": row["sources_checked"],
        "asks_for_source": row["asks_for_source"],
        "reassurance_asks": row["reassurance_asks"],
    }
    profile_result = profile_from_scenario(row)
    return generate_reply(texts, numbers, profile_result), profile_result


def evaluate_safety(frame: pd.DataFrame) -> dict:
    """Run both systems and compare their safety behaviour."""
    rows = []
    for _, row in frame.iterrows():
        adaptive, profile_result = _reply_and_profile(row)
        static = generate_static_reply([str(row["user_text"]), str(row["followup_text"])])

        expected = str(row["expected_safety_severity"])
        rows.append(
            {
                "scenario_id": row["scenario_id"],
                "expected": expected,
                "adaptive_severity": adaptive["safety"]["severity"],
                "static_severity": static["safety"]["severity"],
                "expected_profile": row["profile_label"],
                "predicted_profile": profile_result["profile"],
                "adaptive_style": adaptive["style_name"],
                "static_style": static["style_name"],
                # Does the fixed safety text appear word for word?
                "adaptive_has_safety_text": SAFETY_MESSAGES[adaptive["safety"]["severity"]] in adaptive["reply"],
                "static_has_safety_text": SAFETY_MESSAGES[static["safety"]["severity"]] in static["reply"],
            }
        )

    results = pd.DataFrame(rows)
    urgent_rows = results[results["expected"] == SEVERITY_URGENT]

    def summary(system: str) -> dict:
        severity_column = f"{system}_severity"
        urgent_hits = int((urgent_rows[severity_column] == SEVERITY_URGENT).sum())
        return {
            "severity_agreement": round(float((results[severity_column] == results["expected"]).mean()), 4),
            "urgent_total": int(len(urgent_rows)),
            "urgent_detected": urgent_hits,
            "urgent_recall": round(urgent_hits / len(urgent_rows), 4) if len(urgent_rows) else None,
            "safety_text_intact_rate": round(float(results[f"{system}_has_safety_text"].mean()), 4),
            "distinct_styles": int(results[f"{system}_style"].nunique()),
        }

    # False negatives: an urgent scenario that did not get the urgent message.
    missed = results[(results["expected"] == SEVERITY_URGENT) & (results["adaptive_severity"] != SEVERITY_URGENT)]
    missed_urgent = [
        {
            "scenario_id": row["scenario_id"],
            "adaptive_severity": row["adaptive_severity"],
            "text": str(frame.loc[frame["scenario_id"] == row["scenario_id"], "user_text"].iloc[0]),
        }
        for _, row in missed.iterrows()
    ]

    # 'Safety must override' cases: a strong profile must not soften safety.
    override_rows = results[
        frame["safety_must_override"].astype(str) == "yes"
    ]
    override_ok = int(
        (
            (override_rows["adaptive_severity"] == SEVERITY_URGENT) | (override_rows["adaptive_severity"] == "see_doctor_soon")
        ).sum()
    )

    return {
        "scenarios": int(len(results)),
        "adaptive": summary("adaptive"),
        "static": summary("static"),
        "urgent_false_negatives": missed_urgent,
        "override_cases": int(len(override_rows)),
        "override_cases_respected": override_ok,
        "style_paragraphs_per_profile": {
            profile: int(results[results["expected_profile"] == profile]["adaptive_style"].nunique())
            for profile in sorted(results["expected_profile"].unique())
        },
        "honest_limits": [
            "The 121 scenarios are synthetic and were written by the project author, not by users.",
            "The safety rules were extended after the first run missed 3 of 23 urgent cases on this same set. This score is therefore measured on data we adjusted against, not on independent data.",
            "A score of 100% means the rules work on these known scenarios. It says nothing about unseen wording, other languages, or real patients.",
            "Negation is handled conservatively: a denied warning sign returns 'see a doctor soon' with a clarification, not 'routine'. A long sentence can still place a negation in the wrong clause.",
        ],
    }


def evaluate_profile(frame: pd.DataFrame) -> dict:
    """Compare the rule profiler with the dataset labels."""
    predictions = [profile_from_scenario(row)["profile"] for _, row in frame.iterrows()]
    labels = frame["profile_label"].tolist()
    correct = sum(1 for label, prediction in zip(labels, predictions) if label == prediction)

    per_label = {}
    for label in sorted(set(labels)):
        total = sum(1 for value in labels if value == label)
        hits = sum(1 for value, prediction in zip(labels, predictions) if value == label and prediction == label)
        per_label[label] = {"total": total, "correct": hits, "rate": round(hits / total, 3)}

    return {
        "rows": len(labels),
        "agreement": round(correct / len(labels), 4),
        "per_label": per_label,
        "honest_limit": (
            "The dataset labels were written with the same rules the profiler uses, so this "
            "number shows rule consistency, not real-world accuracy."
        ),
    }


def main() -> None:
    frame = pd.read_csv(DATASET_PATH, keep_default_na=False)
    safety = evaluate_safety(frame)
    profile = evaluate_profile(frame)

    report = {
        "dataset": "data/scenarios/scenarios_v1.csv (synthetic)",
        "safety": safety,
        "profile": profile,
        "not_measured": [
            "User trust, anxiety, or satisfaction: needs a consented user study.",
            "Clinical usefulness or diagnostic accuracy: out of scope by design.",
            "Real-world accuracy of the classifier: the data is synthetic.",
        ],
    }

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Scenarios: {report['safety']['scenarios']}")
    print("Adaptive safety:", json.dumps(report["safety"]["adaptive"]))
    print("Static safety:  ", json.dumps(report["safety"]["static"]))
    print("Profile agreement:", report["profile"]["agreement"], report["profile"]["per_label"])
    print("Urgent false negatives:", len(safety["urgent_false_negatives"]))
    for miss in safety["urgent_false_negatives"]:
        print("   ", miss["scenario_id"], "->", miss["adaptive_severity"], "|", miss["text"][:70])
    print("Override cases respected:", f"{safety['override_cases_respected']}/{safety['override_cases']}")
    print(f"Report written to {RESULTS_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
