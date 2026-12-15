"""Tests for the system evaluation report and final held-out set."""

import json
from pathlib import Path

import pandas as pd

from ai_engine.evaluation.evaluate_final_holdout import CASES_PATH, REPORT_PATH
from ai_engine.evaluation.evaluate_heldout import CASES_PATH as VALIDATION_PATH
from ai_engine.evaluation.evaluate_heldout import load_cases
from ai_engine.evaluation.evaluate_system import RESULTS_PATH, evaluate_system

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEV_PATH = PROJECT_ROOT / "data" / "scenarios" / "scenarios_v1.csv"


def test_final_holdout_file_schema():
    cases = load_cases(CASES_PATH)
    assert len(cases) == 22
    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))
    for case in cases:
        assert case["expected_severity"] in ("urgent", "see_doctor_soon", "routine")
        assert len(case["text"]) > 5
        assert len(case["why"]) > 10
        assert case["expected_severity"] in case.get("acceptable_severities", [case["expected_severity"]])


def test_final_holdout_does_not_leak_from_other_sets():
    final_cases = load_cases(CASES_PATH)
    validation_cases = load_cases(VALIDATION_PATH)
    development = pd.read_csv(DEV_PATH, keep_default_na=False)
    known = {case["text"].strip().lower() for case in validation_cases}
    known |= {str(text).strip().lower() for text in development["user_text"]}
    known |= {str(text).strip().lower() for text in development["followup_text"]}
    shared = [case["id"] for case in final_cases if case["text"].strip().lower() in known]
    assert shared == []


def test_final_holdout_report_exists_and_is_json():
    assert REPORT_PATH.exists()
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    assert report["total"] == 22
    assert "false_negative_ids" in report
    assert "honest_limits" in report
    assert len(report["rows"]) == 22


def test_system_evaluation_metrics_are_present():
    frame = pd.read_csv(DEV_PATH, keep_default_na=False)
    report = evaluate_system(frame)
    assert report["rows"] == 121
    assert report["response_consistency_rate"] == 1.0
    assert report["trust_profile_stability_rate"] == 1.0
    assert report["explainability_rate"] == 1.0
    assert report["uncertainty_communication_rate"] == 1.0
    assert report["safety_rule_behavior"]["safety_text_preservation_adaptive"] == 1.0
    assert report["style_adaptation"]["adaptive_distinct_styles"] > report["style_adaptation"]["static_distinct_styles"]
    assert RESULTS_PATH.exists()
