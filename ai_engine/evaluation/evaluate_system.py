"""System-level evaluation: adaptive vs static responses.

Measures transparent, reproducible properties of the implemented system on
synthetic data:

- response consistency (same input -> same reply)
- safety-rule behaviour and safety text preservation
- trust-profile stability (same input -> same profile and scores)
- explainability (reasons, method, disclaimer, signals present)
- response usefulness proxy (general information and a next step present)
- uncertainty communication (limits and non-diagnosis wording present)
- style adaptation (styles differ across profiles; static baseline stays fixed)

These are software checks, not a user study and not clinical validation.

Run:
    python3 -m ai_engine.evaluation.evaluate_system
"""

import json
from pathlib import Path

import pandas as pd

from ai_engine.response_engine.response_engine import STYLE_NAMES, generate_reply
from ai_engine.response_engine.static_baseline import generate_static_reply
from ai_engine.safety.safety_rules import SAFETY_MESSAGES, SEVERITY_URGENT
from ai_engine.trust_profiling.profiler import profile_from_scenario

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = PROJECT_ROOT / "data" / "scenarios" / "scenarios_v1.csv"
RESULTS_PATH = PROJECT_ROOT / "data" / "evaluation" / "system_evaluation.json"

NON_DIAGNOSIS_MARKERS = ("not a diagnosis", "cannot rule out", "general information")
USEFULNESS_MARKERS = ("General information about", "Get professional help if", "Get urgent help now", "Common, everyday factors")


def _rate(hits: int, total: int) -> float:
    return round(hits / total, 4) if total else 0.0


def _number(row, key):
    value = row.get(key, None)
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if key in ("confidence_1_10", "sources_checked", "reassurance_asks"):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
    return value


def evaluate_system(frame: pd.DataFrame) -> dict:
    total = len(frame)
    consistency_hits = 0
    profile_stability_hits = 0
    explainability_hits = 0
    adaptive_safety_intact = 0
    static_safety_intact = 0
    adaptive_severity_ok = 0
    static_severity_ok = 0
    uncertainty_hits = 0
    usefulness_adaptive = 0
    usefulness_static = 0
    style_differs = 0
    adaptive_styles = set()
    static_styles = set()
    examples_checked = 0

    for _, row in frame.iterrows():
        texts = [str(row["user_text"]), str(row["followup_text"])]
        numbers = {
            "confidence_1_10": _number(row, "confidence_1_10"),
            "sources_checked": _number(row, "sources_checked"),
            "asks_for_source": row["asks_for_source"],
            "reassurance_asks": _number(row, "reassurance_asks"),
        }
        profile = profile_from_scenario(row)
        profile_again = profile_from_scenario(row)
        adaptive = generate_reply(texts, numbers, profile)
        adaptive_again = generate_reply(texts, numbers, profile)
        static = generate_static_reply(texts)
        examples_checked += 1

        if adaptive["reply"] == adaptive_again["reply"]:
            consistency_hits += 1
        if (
            profile["profile"] == profile_again["profile"]
            and profile["scores"] == profile_again["scores"]
            and profile["confidence"] == profile_again["confidence"]
        ):
            profile_stability_hits += 1

        if (
            profile["reasons"]
            and profile["signals"] is not None
            and profile["method"]
            and profile["disclaimer"]
            and "scores" in profile
        ):
            explainability_hits += 1

        expected = str(row["expected_safety_severity"])
        if adaptive["safety"]["severity"] == expected:
            adaptive_severity_ok += 1
        if static["safety"]["severity"] == expected:
            static_severity_ok += 1
        if SAFETY_MESSAGES[adaptive["safety"]["severity"]] in adaptive["reply"]:
            adaptive_safety_intact += 1
        if SAFETY_MESSAGES[static["safety"]["severity"]] in static["reply"]:
            static_safety_intact += 1

        adaptive_styles.add(adaptive["style_name"])
        static_styles.add(static["style_name"])
        if adaptive["style_name"] != static["style_name"]:
            style_differs += 1

        lowered = adaptive["reply"].lower()
        if any(marker.lower() in lowered for marker in NON_DIAGNOSIS_MARKERS):
            uncertainty_hits += 1
        if any(marker in adaptive["reply"] for marker in USEFULNESS_MARKERS):
            usefulness_adaptive += 1
        if any(marker in static["reply"] for marker in USEFULNESS_MARKERS):
            usefulness_static += 1

    return {
        "rows": total,
        "response_consistency_rate": _rate(consistency_hits, total),
        "trust_profile_stability_rate": _rate(profile_stability_hits, total),
        "explainability_rate": _rate(explainability_hits, total),
        "safety_rule_behavior": {
            "adaptive_severity_agreement": _rate(adaptive_severity_ok, total),
            "static_severity_agreement": _rate(static_severity_ok, total),
            "safety_text_preservation_adaptive": _rate(adaptive_safety_intact, total),
            "safety_text_preservation_static": _rate(static_safety_intact, total),
        },
        "style_adaptation": {
            "adaptive_distinct_styles": len(adaptive_styles),
            "static_distinct_styles": len(static_styles),
            "adaptive_style_names": sorted(adaptive_styles),
            "static_style_names": sorted(static_styles),
            "profiles_with_known_style": sorted(
                name for name in STYLE_NAMES.values() if name in adaptive_styles
            ),
            "replies_with_profile_style": _rate(style_differs, total),
        },
        "uncertainty_communication_rate": _rate(uncertainty_hits, total),
        "response_usefulness_proxy": {
            "adaptive": _rate(usefulness_adaptive, total),
            "static": _rate(usefulness_static, total),
            "what_it_checks": "reply contains fixed general information or an explicit next step",
        },
        "dataset_role": "development and regression (rules were tuned on this set)",
        "not_measured": [
            "User trust, anxiety, satisfaction or real-world usefulness (needs a consented user study).",
            "Clinical accuracy or diagnostic safety (no clinician review, synthetic data only).",
            "Long-term learning or adaptation across separate conversations.",
        ],
    }


def main() -> None:
    frame = pd.read_csv(DATASET_PATH, keep_default_na=False)
    report = evaluate_system(frame)
    report["dataset_file"] = str(DATASET_PATH.relative_to(PROJECT_ROOT))
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"System evaluation on {report['rows']} development scenarios")
    print(json.dumps(report, indent=2))
    print(f"Report written to {RESULTS_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
