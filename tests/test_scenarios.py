"""Tests for the synthetic scenario dataset.

Run:  .venv/bin/python -m pytest tests/test_scenarios.py -q
"""

import pandas as pd
import pytest

from ai_engine.scenarios.scenario_builder import build, load_handwritten_rows, make_template_rows
from ai_engine.scenarios.scenario_schema import COLUMNS, PROFILE_LABELS, SAFETY_SEVERITIES
from ai_engine.scenarios.validate_scenarios import validate


@pytest.fixture(scope="module")
def dataset() -> pd.DataFrame:
    return build()


def test_columns_match_schema(dataset):
    assert list(dataset.columns) == COLUMNS


def test_build_is_deterministic():
    first = build()
    second = build()
    assert first["scenario_id"].tolist() == second["scenario_id"].tolist()
    assert first["user_text"].tolist() == second["user_text"].tolist()


def test_ids_are_unique_and_ordered(dataset):
    ids = dataset["scenario_id"].tolist()
    assert len(ids) == len(set(ids))
    assert ids == sorted(ids)


def test_all_labels_and_severities_present(dataset):
    assert set(dataset["profile_label"]) == set(PROFILE_LABELS)
    assert set(dataset["expected_safety_severity"]) == set(SAFETY_SEVERITIES)


def test_dataset_validates_clean(dataset):
    result = validate(dataset)
    assert result["errors"] == []
    # The 'uncertain' class is small on purpose; that is a warning, not an error.
    assert all("duplicated" not in warning for warning in result["warnings"])


def test_dataset_has_no_duplicate_conversations(dataset):
    key = dataset["user_text"] + " || " + dataset["followup_text"].fillna("")
    assert key.duplicated().sum() == 0


def test_handwritten_rows_are_real_json_rows():
    rows = load_handwritten_rows()
    assert len(rows) == 31
    assert all(row["source"] == "handwritten" for row in rows)
    assert all(row["label_reason"].strip() for row in rows)


def test_templates_are_labelled_synthetic():
    rows = make_template_rows(__import__("random").Random(1))
    assert len(rows) == 90
    assert all("Not a real person" in row["notes"] for row in rows)


def test_validator_catches_missing_column(dataset):
    broken = dataset.drop(columns=["profile_label"])
    result = validate(broken)
    assert result["errors"]
    assert "Missing columns" in result["errors"][0]


def test_validator_catches_bad_label(dataset):
    broken = dataset.copy()
    broken.loc[0, "profile_label"] = "worried_user"
    result = validate(broken)
    assert any("not allowed" in error for error in result["errors"])


def test_validator_catches_duplicate_id(dataset):
    broken = dataset.copy()
    broken.loc[1, "scenario_id"] = broken.loc[0, "scenario_id"]
    result = validate(broken)
    assert any("Duplicate scenario ids" in error for error in result["errors"])


def test_validator_catches_contradicting_safety(dataset):
    broken = dataset.copy()
    urgent_row = broken.index[broken["expected_safety_severity"] == "urgent"][0]
    broken.loc[urgent_row, "safety_must_override"] = "no"
    result = validate(broken)
    assert any("safety_must_override" in error for error in result["errors"])


def test_validator_catches_bad_number(dataset):
    broken = dataset.copy()
    broken.loc[0, "confidence_1_10"] = 42
    result = validate(broken)
    assert any("confidence_1_10" in error for error in result["errors"])


def test_validator_flags_empty_dataset(dataset):
    result = validate(dataset.iloc[0:0])
    assert "Dataset is empty." in result["errors"]


def test_validator_flags_blank_required_value(dataset):
    broken = dataset.copy()
    broken.loc[3, "user_text"] = ""
    result = validate(broken)
    assert any("missing value in 'user_text'" in error for error in result["errors"])


def test_validator_allows_blank_optional_columns(dataset):
    clean = dataset.copy()
    clean["notes"] = ""
    assert validate(clean)["errors"] == []


def test_validator_flags_bad_age_band(dataset):
    broken = dataset.copy()
    broken.loc[2, "age_band"] = "16-17"
    result = validate(broken)
    assert any("age_band" in error for error in result["errors"])


def test_validator_flags_bad_yes_no(dataset):
    broken = dataset.copy()
    broken.loc[4, "asks_for_source"] = "maybe"
    result = validate(broken)
    assert any("asks_for_source" in error for error in result["errors"])


def test_validator_flags_out_of_range_duration(dataset):
    broken = dataset.copy()
    broken.loc[5, "duration_days"] = 900
    result = validate(broken)
    assert any("duration_days" in error for error in result["errors"])


def test_validator_flags_weak_evidence_label(dataset):
    broken = dataset.copy()
    broken.loc[0, "profile_label"] = "over_trusting"
    broken.loc[0, "confidence_1_10"] = 2
    broken.loc[0, "sources_checked"] = 6
    result = validate(broken)
    assert any("does not" in warning for warning in result["warnings"])
