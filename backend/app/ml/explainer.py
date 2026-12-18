from typing import Any, Dict, List
import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer

from app.ml.evaluator import load_trained_bundle
from app.ml.features import (
    FEATURE_HUMAN_LABELS,
    MULTI_AGENT_FEATURE_COLUMNS,
    READINESS_CLASSES,
)


def predict_and_explain_readiness(feature_dict: Dict[str, float]) -> Dict[str, Any]:
    """
    Execute the trained Random Forest model inside the Readiness Agent,
    computing explicit tree votes (y = Mode(P1, P2, ..., PT)), class probabilities,
    and genuine SHAP + LIME feature explanations.
    """
    bundle = load_trained_bundle()
    if bundle is None:
        return {
            "status": "model_pending",
            "message": "Placement readiness model training is pending. No prediction or SHAP/LIME explanation generated.",
        }

    pipeline = bundle["pipelines"]["proposed_multi_agent_rf"]
    feature_cols: List[str] = bundle["multi_agent_features"]
    classes: List[str] = list(pipeline.named_steps["classifier"].classes_)

    X_df = pd.DataFrame([[feature_dict.get(c, 0.0) for c in feature_cols]], columns=feature_cols)

    # Transform using fitted imputer + scaler (no leakage)
    imputer = pipeline.named_steps["imputer"]
    scaler = pipeline.named_steps["scaler"]
    rf_clf = pipeline.named_steps["classifier"]

    X_imp = imputer.transform(X_df)
    X_scaled = scaler.transform(X_imp)

    # Individual decision tree predictions: y = Mode(P1, P2, ..., PT)
    tree_votes_raw = [int(tree.predict(X_scaled)[0]) for tree in rf_clf.estimators_]
    vote_counts: Dict[str, int] = {cls: 0 for cls in classes}
    for idx in tree_votes_raw:
        vote_counts[classes[idx]] += 1

    predicted_label = max(vote_counts.items(), key=lambda item: item[1])[0]
    proba_arr = rf_clf.predict_proba(X_scaled)[0]
    probabilities = {cls: round(float(p), 4) for cls, p in zip(classes, proba_arr)}
    predicted_class_idx = classes.index(predicted_label)

    # 1. Genuine SHAP explanation using TreeExplainer
    explainer = shap.TreeExplainer(rf_clf)
    raw_shap = explainer.shap_values(X_scaled)

    if isinstance(raw_shap, list):
        class_shap = np.asarray(raw_shap[predicted_class_idx])[0]
        base_val_raw = explainer.expected_value[predicted_class_idx]
    elif isinstance(raw_shap, np.ndarray) and raw_shap.ndim == 3:
        class_shap = raw_shap[0, :, predicted_class_idx]
        ev = explainer.expected_value
        base_val_raw = ev[predicted_class_idx] if np.ndim(ev) > 0 else ev
    else:
        class_shap = np.asarray(raw_shap)[0]
        base_val_raw = explainer.expected_value

    base_value = float(np.asarray(base_val_raw).item())

    shap_entries = []
    for col, val, sv in zip(feature_cols, X_df.iloc[0].tolist(), class_shap.tolist()):
        shap_entries.append(
            {
                "feature": col,
                "label": FEATURE_HUMAN_LABELS.get(col, col),
                "feature_value": round(float(val), 3),
                "shap_value": round(float(sv), 5),
                "impact": "positive" if sv >= 0 else "negative",
            }
        )
    shap_entries.sort(key=lambda item: abs(item["shap_value"]), reverse=True)

    # 2. Genuine LIME explanation using LimeTabularExplainer on the full pipeline
    lime_bg = bundle.get("lime_training_data")
    lime_entries: List[Dict[str, Any]] = []
    if lime_bg is not None and len(lime_bg) >= 10:
        lime_explainer = LimeTabularExplainer(
            training_data=lime_bg,
            feature_names=feature_cols,
            class_names=classes,
            mode="classification",
            random_state=42,
        )

        def predict_fn(arr: np.ndarray) -> np.ndarray:
            df_tmp = pd.DataFrame(arr, columns=feature_cols)
            return pipeline.predict_proba(df_tmp)

        lime_exp = lime_explainer.explain_instance(
            data_row=X_df.iloc[0].to_numpy(dtype=float),
            predict_fn=predict_fn,
            labels=(predicted_class_idx,),
            num_features=min(8, len(feature_cols)),
            num_samples=400,
        )
        for rule_desc, weight in lime_exp.as_list(label=predicted_class_idx):
            lime_entries.append(
                {
                    "rule": rule_desc,
                    "weight": round(float(weight), 5),
                    "direction": "supports" if weight >= 0 else "opposes",
                }
            )

    top_positive = [e for e in shap_entries if e["shap_value"] > 0][:4]
    top_negative = [e for e in shap_entries if e["shap_value"] < 0][:4]

    return {
        "status": "predicted",
        "model_name": "Proposed Explainable Multi-Agent Random Forest",
        "predicted_label": predicted_label,
        "probabilities": probabilities,
        "tree_votes": {
            "total_trees": len(rf_clf.estimators_),
            "counts": vote_counts,
            "majority_rule": "y = Mode(P1, P2, ..., PT)",
        },
        "base_value": round(base_value, 5),
        "shap_values": shap_entries,
        "lime_weights": lime_entries,
        "top_positive_factors": top_positive,
        "top_negative_factors": top_negative,
        "is_synthetic_context": bool(bundle.get("is_synthetic_demo", True)),
    }
