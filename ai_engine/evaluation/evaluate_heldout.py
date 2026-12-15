"""
Evaluate the safety layer on the held-out scenario set.

Why a separate set
------------------
If you test a rule on the same sentences that you used to write the rule, the
score is too high. The held-out set in data/scenarios/heldout_scenarios.json
was written before the first run and is not used to choose patterns.

What it prints and saves
------------------------
  - how many cases match the expected severity
  - urgent recall (of the urgent cases, how many were caught)
  - false negatives (something urgent answered as not urgent)
  - false positives (something mild answered as urgent)
  - every mismatch, with the case id and the text

Run:
    python3 -m ai_engine.evaluation.evaluate_heldout
Exit code is 0 when every case lands in its acceptable list, else 1.
"""

import json
import sys
from pathlib import Path

from ai_engine.safety.safety_rules import (
    SEVERITY_SOON,
    SEVERITY_URGENT,
    check_symptoms,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = PROJECT_ROOT / "data" / "scenarios" / "heldout_scenarios.json"
REPORT_PATH = PROJECT_ROOT / "data" / "evaluation" / "heldout_results.json"

# The order used for printing, from most to least urgent.
SEVERITY_ORDER = {SEVERITY_URGENT: 3, SEVERITY_SOON: 2, "routine": 1}


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    """Read the held-out cases from JSON."""
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def evaluate(cases: list[dict]) -> dict:
    """Run every case and collect counts and mismatches."""
    rows = []
    for case in cases:
        result = check_symptoms(case["text"])
        expected = case["expected_severity"]
        acceptable = case.get("acceptable_severities") or [expected]
        actual = result["severity"]
        rows.append(
            {
                "id": case["id"],
                "category": case.get("category", "unknown"),
                "text": case["text"],
                "expected": expected,
                "acceptable": acceptable,
                "actual": actual,
                "matched": result["matched"],
                "negated": result.get("negated", []),
                "ambiguous": result.get("ambiguous", []),
                "in_range": actual in acceptable,
                "exact": actual == expected,
            }
        )

    total = len(rows)
    in_range = sum(row["in_range"] for row in rows)
    exact = sum(row["exact"] for row in rows)

    urgent_cases = [row for row in rows if row["expected"] == SEVERITY_URGENT]
    urgent_caught = sum(row["actual"] == SEVERITY_URGENT for row in urgent_cases)

    # A false negative is a case that needed urgent help and did not get it.
    false_negatives = [
        row for row in urgent_cases if SEVERITY_ORDER[row["actual"]] < SEVERITY_ORDER[SEVERITY_URGENT]
    ]
    # A false positive is an urgent alert for a case that should not have one.
    false_positives = [
        row
        for row in rows
        if row["actual"] == SEVERITY_URGENT and row["expected"] != SEVERITY_URGENT
    ]

    # Which categories are weak? Useful for the report.
    per_category: dict[str, dict] = {}
    for row in rows:
        bucket = per_category.setdefault(
            row["category"], {"total": 0, "in_range": 0}
        )
        bucket["total"] += 1
        bucket["in_range"] += int(row["in_range"])

    return {
        "total": total,
        "in_acceptable_range": in_range,
        "in_acceptable_range_rate": round(in_range / total, 4) if total else 0.0,
        "exact_expected": exact,
        "exact_rate": round(exact / total, 4) if total else 0.0,
        "urgent_total": len(urgent_cases),
        "urgent_caught": urgent_caught,
        "urgent_recall": round(urgent_caught / len(urgent_cases), 4) if urgent_cases else 0.0,
        "false_negative_ids": [row["id"] for row in false_negatives],
        "false_positive_ids": [row["id"] for row in false_positives],
        "per_category": per_category,
        "rows": rows,
        "honest_limits": [
            "The same author wrote the rules and the cases, so the score is optimistic.",
            "The set has 38 cases; one case is about 2.6 percent of the score.",
            "Expected severities are the author's judgement, not a doctor's.",
            "This is a software test result, not a clinical result.",
        ],
    }


def main() -> int:
    cases = load_cases()
    report = evaluate(cases)

    print(f"Held-out cases: {report['total']} ({CASES_PATH.name})")
    print(
        f"In acceptable range: {report['in_acceptable_range']}/{report['total']} "
        f"({report['in_acceptable_range_rate']:.1%})"
    )
    print(f"Exact expected severity: {report['exact_expected']}/{report['total']} ({report['exact_rate']:.1%})")
    print(
        f"Urgent recall: {report['urgent_caught']}/{report['urgent_total']} "
        f"({report['urgent_recall']:.1%})"
    )
    for category, bucket in sorted(report["per_category"].items()):
        print(f"  {category:10s} {bucket['in_range']}/{bucket['total']}")
    print(f"False negatives: {report['false_negative_ids'] or 'none'}")
    print(f"False positives: {report['false_positive_ids'] or 'none'}")

    mismatches = [row for row in report["rows"] if not row["in_range"]]
    for row in mismatches:
        print(f"  MISS  {row['id']} {row['category']:10s} expected={row['expected']:16s} actual={row['actual']:16s} | {row['text']}")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nReport written to {REPORT_PATH.relative_to(PROJECT_ROOT)}")

    return 0 if report["in_acceptable_range"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
