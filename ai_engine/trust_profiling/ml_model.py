"""
The trained trust-profile classifier (TF-IDF + logistic regression).

How it works, in three steps
----------------------------
1. TF-IDF turns text into numbers. Each word gets a weight: a word that
   appears in many rows (like "the") gets a low weight; a word that is rare
   and useful (like "skeptical") gets a high weight.
2. Logistic regression learns one weight per word per class. It then gives
   three scores, one per class.
3. The class with the highest score wins, unless the top score is too low.
   Then we answer "uncertain", which is honest.

IMPORTANT, and this goes in the report
--------------------------------------
- The model is trained ONLY on our synthetic scenarios.
- The template rows share sentences between the train and test split, so the
  test score is optimistic. It measures "can the model learn our templates",
  not "does it work on real people".
- We do not claim real-world accuracy from this number.

Run the report:
    python3 -m ai_engine.trust_profiling.ml_model
"""

import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = PROJECT_ROOT / "data" / "scenarios" / "scenarios_v1.csv"
REPORT_PATH = PROJECT_ROOT / "data" / "evaluation" / "ml_report.json"

# Labels the model learns. "uncertain" is not learned: it is the answer when
# the model is not confident enough.
TRAINED_LABELS = ["balanced", "over_trusting", "under_trusting"]

# Below this top probability we answer "uncertain" instead of a class.
UNCERTAIN_THRESHOLD = 0.45

RANDOM_STATE = 42


def load_texts(path: Path = DATASET_PATH) -> pd.DataFrame:
    """Read the dataset and join the two turns into one text column."""
    frame = pd.read_csv(path, keep_default_na=False)
    frame["text"] = (frame["user_text"].astype(str) + " " + frame["followup_text"].astype(str)).str.strip()
    return frame


def train_model(frame: pd.DataFrame) -> Pipeline:
    """Build and fit the text pipeline on every labelled row."""
    data = frame[frame["profile_label"].isin(TRAINED_LABELS)]
    pipeline = Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),  # single words and word pairs
                    min_df=2,            # ignore words that appear once
                    sublinear_tf=True,
                ),
            ),
            # class_weight="balanced" makes the small classes count more, so
            # the model does not simply always answer "over_trusting".
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE)),
        ]
    )
    pipeline.fit(data["text"], data["profile_label"])
    return pipeline


def predict(pipeline: Pipeline, texts: list[str]) -> dict:
    """Predict one profile for a conversation, with an honest confidence."""
    joined = " ".join(text for text in texts if text)
    probabilities = pipeline.predict_proba([joined])[0]
    classes = list(pipeline.classes_)
    best_index = int(probabilities.argmax())
    best_label = classes[best_index]
    best_probability = float(probabilities[best_index])

    if best_probability < UNCERTAIN_THRESHOLD:
        label = "uncertain"
    else:
        label = best_label

    return {
        "profile": label,
        "confidence": round(best_probability, 3),
        "probabilities": {cls: round(float(p), 3) for cls, p in zip(classes, probabilities)},
        "method": "Trained TF-IDF + logistic regression on synthetic scenarios.",
        "note": (
            "Trained on synthetic template text only. The score is not evidence of "
            "real-world accuracy and is not a clinical result."
        ),
    }


def evaluate(frame: pd.DataFrame) -> dict:
    """Train on a part of the data, test on the rest, and record the score."""
    data = frame[frame["profile_label"].isin(TRAINED_LABELS)]
    train_texts, test_texts, train_labels, test_labels = train_test_split(
        data["text"],
        data["profile_label"],
        test_size=0.25,
        random_state=RANDOM_STATE,
        stratify=data["profile_label"],
    )

    pipeline = Pipeline(
        steps=[
            ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE)),
        ]
    )
    pipeline.fit(train_texts, train_labels)
    predictions = pipeline.predict(test_texts)

    return {
        "trained_on": "data/scenarios/scenarios_v1.csv (synthetic only)",
        "train_rows": int(len(train_texts)),
        "test_rows": int(len(test_texts)),
        "accuracy": round(float(accuracy_score(test_labels, predictions)), 4),
        "macro_f1": round(
            float(classification_report(test_labels, predictions, output_dict=True)["macro avg"]["f1-score"]), 4
        ),
        "per_class": {
            cls: {
                "precision": round(metrics["precision"], 3),
                "recall": round(metrics["recall"], 3),
                "f1": round(metrics["f1-score"], 3),
                "support": int(metrics["support"]),
            }
            for cls, metrics in classification_report(test_labels, predictions, output_dict=True).items()
            if cls in TRAINED_LABELS
        },
        "confusion_matrix": {
            "labels": sorted(set(test_labels)),
            "rows": confusion_matrix(test_labels, predictions, labels=sorted(set(test_labels))).tolist(),
        },
        "honest_limits": [
            "Synthetic data only: no real users took part.",
            "Template sentences appear in both the train and the test split, so this score is optimistic.",
            "The dataset has 3 simple classes with clear wording, so a high score is expected and does not prove real-world value.",
            "The rule-based profiler is the primary method in the app; this model is shown next to it as a comparison.",
        ],
    }


def main() -> None:
    frame = load_texts()
    report = evaluate(frame)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Train on everything and keep the model in memory for the app to use.
    pipeline = train_model(frame)
    demo = predict(pipeline, ["i have a headache. i do not trust any site, show me the study", ""])

    print(json.dumps({key: report[key] for key in ("train_rows", "test_rows", "accuracy", "macro_f1")}, indent=2))
    print("per class:", json.dumps(report["per_class"], indent=2))
    print("demo prediction:", json.dumps(demo, indent=2))
    print(f"Report written to {REPORT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
