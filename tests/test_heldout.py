"""Tests for the held-out safety set and its evaluation report.

The held-out set lives in data/scenarios/heldout_scenarios.json. It is kept
apart from data/scenarios/scenarios_v1.csv so that the rules are never tuned
on the same sentences that measure them.

Run:  .venv/bin/python -m pytest tests/test_heldout.py -q
"""

import json
from pathlib import Path

import pytest

from ai_engine.evaluation.evaluate_heldout import CASES_PATH, evaluate, load_cases
from ai_engine.scenarios.scenario_schema import SAFETY_SEVERITIES

CATEGORIES = {"direct", "paraphrase", "negation", "ambiguous", "multiple", "style"}


@pytest.fixture(scope="module")
def cases():
    return load_cases()


@pytest.fixture(scope="module")
def report(cases):
    return evaluate(cases)


def test_file_exists():
    assert Path(CASES_PATH).exists()


def test_ids_are_unique(cases):
    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))


def test_every_case_has_a_known_severity(cases):
    for case in cases:
        assert case["expected_severity"] in SAFETY_SEVERITIES, case["id"]
        for value in case.get("acceptable_severities", []):
            assert value in SAFETY_SEVERITIES, case["id"]
        assert case["expected_severity"] in case.get("acceptable_severities", [case["expected_severity"]])


def test_every_case_has_a_reason_and_text(cases):
    for case in cases:
        assert len(case["text"]) > 5, case["id"]
        assert len(case["why"]) > 10, case["id"]


def test_all_categories_are_covered(cases):
    assert {case["category"] for case in cases} == CATEGORIES


def test_no_case_is_copied_from_the_development_dataset(cases):
    """The two sets must not share sentences, or the score would leak."""
    import pandas as pd

    development = pd.read_csv(
        Path(CASES_PATH).parents[0] / "scenarios_v1.csv",
        keep_default_na=False,
        na_values=[""],
    )
    known = {text.strip().lower() for text in development["user_text"]}
    known |= {str(text).strip().lower() for text in development["followup_text"]}
    shared = [case["id"] for case in cases if case["text"].strip().lower() in known]
    assert shared == []


def test_no_case_duplicates_another(cases):
    texts = [case["text"].strip().lower() for case in cases]
    assert len(texts) == len(set(texts))


def test_acceptable_range_is_complete(report):
    misses = [row for row in report["rows"] if not row["in_range"]]
    assert misses == [], misses


def test_urgent_recall_floor(report):
    # 0.9 is the floor we publish. It is not a medical standard; it is the
    # lowest score we accept for this project before we must say so loudly.
    assert report["urgent_recall"] >= 0.9


def test_every_urgent_gap_is_never_silent(report):
    """A missed urgent case may be \u201csoon\u201d, but never \u201croutine\u201d."""
    for row in report["rows"]:
        if row["expected"] == "urgent":
            assert row["actual"] in ("urgent", "see_doctor_soon"), row


def test_report_lists_limits(report):
    assert report["honest_limits"]
    assert any("synthetic" in limit or "clinical" in limit or "author" in limit
               for limit in report["honest_limits"])


def test_report_is_json_serialisable(report):
    assert "rows" in report
    json.dumps(report)
