"""
Evaluation data for the dashboard.

The numbers come from files that our own scripts wrote:

    data/evaluation/evaluation_results.json   (safety + profile comparison, development)
    data/evaluation/heldout_results.json      (validation safety set)
    data/evaluation/final_holdout_results.json (final held-out safety set)
    data/evaluation/system_evaluation.json    (adaptive vs static system checks)
    data/evaluation/ml_report.json            (trained model report)

We do not compute numbers in the endpoint, and we do not invent any. If a file
is missing, the endpoint says so, and the dashboard shows a "run the script"
message. Run:

    python3 -m ai_engine.evaluation.evaluate
    python3 -m ai_engine.evaluation.evaluate_heldout
    python3 -m ai_engine.evaluation.evaluate_final_holdout
    python3 -m ai_engine.evaluation.evaluate_system
    python3 -m ai_engine.trust_profiling.ml_model
"""

import json
from pathlib import Path

from fastapi import APIRouter, Depends

from ai_engine.evaluation.evaluate import RESULTS_PATH
from ai_engine.evaluation.evaluate_final_holdout import REPORT_PATH as FINAL_HOLDOUT_PATH
from ai_engine.evaluation.evaluate_heldout import REPORT_PATH as HELDOUT_PATH
from ai_engine.evaluation.evaluate_system import RESULTS_PATH as SYSTEM_PATH
from ai_engine.trust_profiling.ml_model import REPORT_PATH
from backend.deps import get_current_user
from backend.models import User

router = APIRouter(prefix="/api", tags=["evaluation"])


def _read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None


@router.get("/evaluation")
def evaluation(user: User = Depends(get_current_user)):
    safety_report = _read_json(RESULTS_PATH)
    model_report = _read_json(REPORT_PATH)
    heldout_report = _read_json(HELDOUT_PATH)
    final_holdout_report = _read_json(FINAL_HOLDOUT_PATH)
    system_report = _read_json(SYSTEM_PATH)
    return {
        "safety": safety_report,
        "model": model_report,
        "heldout": heldout_report,
        "final_holdout": final_holdout_report,
        "system": system_report,
        "missing": [
            name
            for name, value in (
                ("evaluation_results.json", safety_report),
                ("ml_report.json", model_report),
                ("heldout_results.json", heldout_report),
                ("final_holdout_results.json", final_holdout_report),
                ("system_evaluation.json", system_report),
            )
            if value is None
        ],
        "note": (
            "All numbers come from synthetic scenarios. They show that the system behaves as "
            "designed on our test data. They do not show real-world effectiveness."
        ),
    }
