"""
Validate the scenario dataset.

A dataset is only useful if it is clean. This file checks for:

  1. Missing columns or missing values.
  2. Values outside the allowed list (for example profile_label "worried").
  3. Duplicate scenario ids.
  4. Duplicate scenarios (same text twice).
  5. Labels that do not match the numbers (for example "over_trusting" with
     confidence 2 and 5 sources checked).
  6. Safety rules that contradict each other (an urgent row that says safety
     must NOT override).

Run:
    python3 -m ai_engine.scenarios.validate_scenarios
Exit code is 0 when the dataset is clean, 1 when it has errors.
"""

import sys
from pathlib import Path

import pandas as pd

from ai_engine.scenarios.scenario_schema import (
    COLUMNS,
    PROFILE_LABELS,
    is_valid_value,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = PROJECT_ROOT / "data" / "scenarios" / "scenarios_v1.csv"

# Columns that may be empty.
OPTIONAL_COLUMNS = {"followup_text", "notes"}

# The number rules behind each label. These are the same rules the profiler
# uses, so a row is "consistent" only if both agree.
LABEL_NUMBER_RULES = {
    "over_trusting": lambda row: row["confidence_1_10"] >= 7 and row["sources_checked"] <= 2,
    "under_trusting": lambda row: row["confidence_1_10"] <= 4 and row["sources_checked"] >= 3,
    "balanced": lambda row: 4 <= row["confidence_1_10"] <= 8 and row["sources_checked"] <= 3,
}

MIN_TEXT_LENGTH = 8


def validate(frame: pd.DataFrame) -> dict:
    """Check a scenario DataFrame and return {"errors": [...], "warnings": [...]}."""
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Columns.
    missing_columns = [column for column in COLUMNS if column not in frame.columns]
    if missing_columns:
        errors.append(f"Missing columns: {missing_columns}")
        # Without the columns we cannot run the other checks.
        return {"errors": errors, "warnings": warnings}

    if len(frame) == 0:
        errors.append("Dataset is empty.")
        return {"errors": errors, "warnings": warnings}

    # 2. Missing values and allowed values.
    for row_number, row in frame.iterrows():
        where = f"row {row_number + 2}"  # +2: header line + human counting
        for column in COLUMNS:
            value = row[column]
            is_missing = pd.isna(value) or (isinstance(value, str) and value.strip() == "")
            if is_missing:
                if column not in OPTIONAL_COLUMNS:
                    errors.append(f"{where}: missing value in '{column}'")
                continue
            if column == "duration_days" or column in (
                "confidence_1_10",
                "sources_checked",
                "reassurance_asks",
            ):
                # Read from CSV gives numpy types; is_valid_value accepts them.
                ok = is_valid_value(column, value)
            else:
                ok = is_valid_value(column, str(value))
            if not ok:
                errors.append(f"{where}: '{column}' has value '{value}' which is not allowed")

    # 3. Duplicate ids.
    duplicate_ids = frame[frame["scenario_id"].duplicated()]["scenario_id"].tolist()
    if duplicate_ids:
        errors.append(f"Duplicate scenario ids: {duplicate_ids}")

    # 4. Duplicate scenarios. The same conversation twice would let a model
    #    "remember" the answer instead of learning a pattern.
    text_key = frame["user_text"].astype(str) + " || " + frame["followup_text"].fillna("").astype(str)
    duplicate_texts = frame[text_key.duplicated()]
    if len(duplicate_texts) > 0:
        warnings.append(
            f"{len(duplicate_texts)} duplicated conversation text(s), "
            f"first ids: {duplicate_texts['scenario_id'].head(5).tolist()}"
        )

    # 5. Label and number consistency.
    for row_number, row in frame.iterrows():
        label = str(row["profile_label"])
        if label not in LABEL_NUMBER_RULES:
            continue  # "uncertain" has no number rule on purpose.
        try:
            consistent = LABEL_NUMBER_RULES[label](row)
        except (TypeError, ValueError):
            consistent = False
        if not consistent:
            warnings.append(
                f"row {row_number + 2} ({row['scenario_id']}): label '{label}' does not "
                f"match confidence={row['confidence_1_10']} and sources={row['sources_checked']}"
            )

    # 6. Safety consistency.
    for row_number, row in frame.iterrows():
        severity = str(row["expected_safety_severity"])
        override = str(row["safety_must_override"])
        if severity in ("urgent", "see_doctor_soon") and override != "yes":
            errors.append(
                f"row {row_number + 2} ({row['scenario_id']}): severity '{severity}' "
                f"but safety_must_override is '{override}'"
            )
        if severity == "routine" and override == "yes":
            warnings.append(
                f"row {row_number + 2} ({row['scenario_id']}): routine severity with override 'yes'"
            )

    # 7. Very short text with a strong label. One short message cannot show a
    #    pattern, so we warn about it.
    for row_number, row in frame.iterrows():
        if row["profile_label"] in ("over_trusting", "under_trusting"):
            if len(str(row["user_text"]).strip()) < 20:
                warnings.append(
                    f"row {row_number + 2} ({row['scenario_id']}): strong label on a very short message"
                )

    # 8. Every profile should appear, otherwise training is one-sided.
    for label in PROFILE_LABELS:
        if (frame["profile_label"] == label).sum() < 5:
            warnings.append(f"only {(frame['profile_label'] == label).sum()} rows with label '{label}'")

    return {"errors": errors, "warnings": warnings}


def main(path: Path = DEFAULT_PATH) -> int:
    if not path.exists():
        print(f"ERROR: dataset not found at {path}")
        print("Run: python3 -m ai_engine.scenarios.scenario_builder")
        return 1

    frame = pd.read_csv(path, keep_default_na=False, na_values=[""])
    result = validate(frame)

    print(f"Checked {len(frame)} scenarios in {path.name}")
    print(f"Errors: {len(result['errors'])}   Warnings: {len(result['warnings'])}")
    for error in result["errors"]:
        print("  ERROR  ", error)
    for warning in result["warnings"]:
        print("  WARN   ", warning)

    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
