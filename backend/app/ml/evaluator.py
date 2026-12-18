import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from app.config import get_settings
from app.ml.dataset_generator import generate_synthetic_demo_dataset
from app.ml.features import (
    BASELINE_FEATURE_COLUMNS,
    MULTI_AGENT_FEATURE_COLUMNS,
    READINESS_CLASSES,
)

settings = get_settings()

BUNDLE_FILENAME = "skillora_readiness_bundle.joblib"
EVAL_FILENAME = "evaluation_results.json"


def _model_dir() -> Path:
    p = Path(settings.MODEL_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _dataset_dir() -> Path:
    p = Path(settings.DATASET_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def validate_labeled_dataset(df: pd.DataFrame) -> None:
    """Validate dataset contains required features and valid readiness labels without inventing labels."""
    if "readiness_label" not in df.columns:
        raise ValueError(
            "Dataset does not contain a 'readiness_label' column. "
            "Skillora does not silently fabricate readiness labels for research evaluation."
        )

    valid_labels = set(READINESS_CLASSES)
    present_labels = set(df["readiness_label"].dropna().astype(str).str.strip().unique())
    invalid = present_labels - valid_labels
    if invalid:
        raise ValueError(
            f"Invalid readiness_label values found: {sorted(invalid)}. "
            f"Expected values from {READINESS_CLASSES}."
        )
    if len(present_labels) < 2:
        raise ValueError("Dataset must contain at least 2 distinct readiness classes for stratified splitting.")

    missing_cols = [c for c in MULTI_AGENT_FEATURE_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required feature columns: {missing_cols}")

    if len(df) < 30:
        raise ValueError("Dataset must contain at least 30 rows for a reliable 80/20 train/test split.")


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, labels: List[str]) -> Dict[str, Any]:
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    report = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_precision": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "weighted_recall": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "confusion_matrix": {
            "labels": labels,
            "matrix": cm.tolist(),
        },
        "classification_report": report,
    }


def train_and_evaluate_models(
    dataset_path: Optional[Path] = None,
    use_synthetic_demo: bool = True,
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Train Decision Tree, Naive Bayes, Logistic Regression, Random Forest (Baseline),
    and the Proposed Explainable Multi-Agent Random Forest on an identical stratified 80/20 split.
    Preprocessing is fitted strictly on training data to prevent data leakage.
    """
    if dataset_path is None:
        demo_path = _dataset_dir() / "placement_synthetic_demo.csv"
        if not demo_path.exists():
            generate_synthetic_demo_dataset(demo_path, n_samples=600, seed=random_seed)
        dataset_path = demo_path
        is_synthetic = True
    else:
        is_synthetic = use_synthetic_demo

    df = pd.read_csv(dataset_path)
    if "is_synthetic_demo" in df.columns:
        is_synthetic = bool(df["is_synthetic_demo"].iloc[0])

    validate_labeled_dataset(df)

    df = df.dropna(subset=["readiness_label"]).copy()
    df["readiness_label"] = df["readiness_label"].astype(str).str.strip()

    X_full = df[MULTI_AGENT_FEATURE_COLUMNS].copy()
    y = df["readiness_label"].values

    # Single stratified 80/20 split shared by all models
    X_train_full, X_test_full, y_train, y_test = train_test_split(
        X_full,
        y,
        test_size=0.20,
        random_state=random_seed,
        stratify=y,
    )

    X_train_base = X_train_full[BASELINE_FEATURE_COLUMNS]
    X_test_base = X_test_full[BASELINE_FEATURE_COLUMNS]

    model_specs = [
        {
            "key": "decision_tree",
            "display_name": "Decision Tree",
            "features": BASELINE_FEATURE_COLUMNS,
            "X_train": X_train_base,
            "X_test": X_test_base,
            "estimator": DecisionTreeClassifier(max_depth=7, min_samples_leaf=4, random_state=random_seed),
            "note": "Traditional baseline classifier on core academic, skill, and assessment features.",
        },
        {
            "key": "naive_bayes",
            "display_name": "Naive Bayes",
            "features": BASELINE_FEATURE_COLUMNS,
            "X_train": X_train_base,
            "X_test": X_test_base,
            "estimator": GaussianNB(),
            "note": "Traditional probabilistic baseline classifier on core features.",
        },
        {
            "key": "logistic_regression",
            "display_name": "Logistic Regression",
            "features": BASELINE_FEATURE_COLUMNS,
            "X_train": X_train_base,
            "X_test": X_test_base,
            "estimator": LogisticRegression(max_iter=1500, random_state=random_seed),
            "note": "Traditional linear multiclass baseline on standardized core features.",
        },
        {
            "key": "random_forest",
            "display_name": "Random Forest",
            "features": BASELINE_FEATURE_COLUMNS,
            "X_train": X_train_base,
            "X_test": X_test_base,
            "estimator": RandomForestClassifier(
                n_estimators=120, max_depth=10, min_samples_leaf=2, random_state=random_seed
            ),
            "note": "Traditional Random Forest baseline on core features (without multi-agent skill-gap alignment).",
        },
        {
            "key": "proposed_multi_agent_rf",
            "display_name": "Proposed Explainable Multi-Agent AI Framework",
            "features": MULTI_AGENT_FEATURE_COLUMNS,
            "X_train": X_train_full,
            "X_test": X_test_full,
            "estimator": RandomForestClassifier(
                n_estimators=120, max_depth=10, min_samples_leaf=2, random_state=random_seed
            ),
            "note": (
                "Uses the same Random Forest classification algorithm inside the Readiness Agent, "
                "combined with Profile Agent aggregation, Skill-Gap Agent cosine similarity & gap features, "
                "SHAP/LIME explainability, and Recommendation orchestration."
            ),
        },
    ]

    trained_pipelines: Dict[str, Pipeline] = {}
    evaluation_rows: List[Dict[str, Any]] = []

    for spec in model_specs:
        pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("classifier", spec["estimator"]),
            ]
        )
        pipeline.fit(spec["X_train"], y_train)
        y_pred = pipeline.predict(spec["X_test"])
        metrics = _compute_metrics(y_test, y_pred, READINESS_CLASSES)

        trained_pipelines[spec["key"]] = pipeline
        evaluation_rows.append(
            {
                "model_key": spec["key"],
                "model_name": spec["display_name"],
                "feature_count": len(spec["features"]),
                "note": spec["note"],
                **metrics,
            }
        )

    # Save trained bundle including training matrix for LIME background distribution
    bundle = {
        "pipelines": trained_pipelines,
        "baseline_features": BASELINE_FEATURE_COLUMNS,
        "multi_agent_features": MULTI_AGENT_FEATURE_COLUMNS,
        "classes": READINESS_CLASSES,
        "lime_training_data": X_train_full.to_numpy(dtype=float),
        "is_synthetic_demo": is_synthetic,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": Path(dataset_path).name,
    }
    joblib.dump(bundle, _model_dir() / BUNDLE_FILENAME)

    # Global Random Forest feature importances for the proposed model
    rf_pipeline = trained_pipelines["proposed_multi_agent_rf"]
    rf_clf = rf_pipeline.named_steps["classifier"]
    global_importances = [
        {"feature": col, "importance": round(float(imp), 4)}
        for col, imp in sorted(
            zip(MULTI_AGENT_FEATURE_COLUMNS, rf_clf.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    ]

    eval_summary = {
        "status": "trained",
        "trained_at": bundle["trained_at"],
        "dataset_name": Path(dataset_path).name,
        "is_synthetic_demo": is_synthetic,
        "dataset_disclaimer": (
            "Synthetic demonstration dataset results — for system testing and demonstration only, not real student findings."
            if is_synthetic
            else "Evaluated on uploaded labeled dataset."
        ),
        "split_protocol": {
            "train_ratio": 0.80,
            "test_ratio": 0.20,
            "stratified": True,
            "random_seed": random_seed,
            "total_samples": int(len(df)),
            "train_samples": int(len(X_train_full)),
            "test_samples": int(len(X_test_full)),
            "class_distribution_test": {
                cls: int(np.sum(y_test == cls)) for cls in READINESS_CLASSES
            },
        },
        "models": evaluation_rows,
        "global_feature_importances": global_importances,
    }

    (_model_dir() / EVAL_FILENAME).write_text(
        json.dumps(eval_summary, indent=2), encoding="utf-8"
    )
    return eval_summary


def get_evaluation_results() -> Dict[str, Any]:
    eval_file = _model_dir() / EVAL_FILENAME
    if not eval_file.exists():
        return {
            "status": "pending",
            "message": "Model training is pending. Train the models using the research evaluation module before viewing metrics.",
            "models": [],
        }
    return json.loads(eval_file.read_text(encoding="utf-8"))


def load_trained_bundle() -> Optional[Dict[str, Any]]:
    bundle_file = _model_dir() / BUNDLE_FILENAME
    if not bundle_file.exists():
        return None
    return joblib.load(bundle_file)
