from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.ml.explainer import predict_and_explain_readiness
from app.ml.features import build_student_feature_dict
from app.models.entities import ModelPrediction, ShapLimeExplanation


class ReadinessAgent:
    """
    Agent 3: Runs the trained Random Forest model (y = Mode(P1..PT)) and generates
    actual SHAP & LIME feature contributions.
    NOTE: Readiness labels (Low/Medium/High) are strictly for internal research evaluation
    and placement-team analytics; they are NEVER displayed in student two-line feedback.
    """

    name = "ReadinessAgent"

    def run(
        self,
        db: Session,
        profile_output: Dict[str, Any],
        skill_gap_output: Dict[str, Any],
        assessment_result_id: Optional[int] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        feature_dict = build_student_feature_dict(profile_output, skill_gap_output)
        result = predict_and_explain_readiness(feature_dict)

        if result.get("status") != "predicted":
            return {
                "status": "model_pending",
                "message": result.get("message", "Model training is pending."),
                "feature_vector": feature_dict,
                "top_positive_factors": [],
                "top_negative_factors": [],
            }

        if persist:
            pred_row = ModelPrediction(
                student_id=profile_output["student_id"],
                assessment_result_id=assessment_result_id,
                model_name=result["model_name"],
                predicted_label=result["predicted_label"],
                probabilities_json=result["probabilities"],
                tree_votes_json=result["tree_votes"],
                feature_vector_json=feature_dict,
                is_synthetic_context=result["is_synthetic_context"],
            )
            db.add(pred_row)
            db.flush()

            exp_row = ShapLimeExplanation(
                model_prediction_id=pred_row.id,
                shap_values_json=result["shap_values"],
                lime_weights_json=result["lime_weights"],
                top_positive_factors=result["top_positive_factors"],
                top_negative_factors=result["top_negative_factors"],
                base_value=result["base_value"],
            )
            db.add(exp_row)
            db.flush()

        return {
            "status": "predicted",
            "model_name": result["model_name"],
            "predicted_label": result["predicted_label"],
            "probabilities": result["probabilities"],
            "tree_votes": result["tree_votes"],
            "base_value": result["base_value"],
            "shap_values": result["shap_values"],
            "lime_weights": result["lime_weights"],
            "top_positive_factors": result["top_positive_factors"],
            "top_negative_factors": result["top_negative_factors"],
            "feature_vector": feature_dict,
            "is_synthetic_context": result["is_synthetic_context"],
        }
