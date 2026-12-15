"""Evaluate the safety layer once on the final held-out set.

This set was written after the safety rules were finalised for this phase and
is not used to choose patterns. The result is reported as measured, including
any misses.

Run:
    python3 -m ai_engine.evaluation.evaluate_final_holdout
"""

import json
import sys
from pathlib import Path

from ai_engine.evaluation.evaluate_heldout import evaluate, load_cases

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = PROJECT_ROOT / "data" / "scenarios" / "final_holdout_scenarios.json"
REPORT_PATH = PROJECT_ROOT / "data" / "evaluation" / "final_holdout_results.json"


def main() -> int:
    cases = load_cases(CASES_PATH)
    report = evaluate(cases)
    report["dataset_role"] = "final held-out evaluation (not used for tuning)"
    report["cases_file"] = str(CASES_PATH.relative_to(PROJECT_ROOT))
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Final held-out cases: {report['total']} ({CASES_PATH.name})")
    print(
        f"In acceptable range: {report['in_acceptable_range']}/{report['total']} "
        f"({report['in_acceptable_range_rate']:.1%})"
    )
    print(f"Exact expected severity: {report['exact_expected']}/{report['total']} ({report['exact_rate']:.1%})")
    print(f"Urgent recall: {report['urgent_caught']}/{report['urgent_total']} ({report['urgent_recall']:.1%})")
    for category, bucket in sorted(report["per_category"].items()):
        print(f"  {category:12s} {bucket['in_range']}/{bucket['total']}")
    print(f"False negatives: {report['false_negative_ids'] or 'none'}")
    print(f"False positives: {report['false_positive_ids'] or 'none'}")
    for row in report["rows"]:
        if not row["in_range"]:
            print(f"  MISS  {row['id']} expected={row['expected']} actual={row['actual']} | {row['text']}")
    print(f"Report written to {REPORT_PATH.relative_to(PROJECT_ROOT)}")
    return 0 if report["in_acceptable_range"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
