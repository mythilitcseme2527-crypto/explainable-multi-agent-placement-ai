from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.agents.profile_agent import ProfileAgent
from app.agents.skill_gap_agent import SkillGapAgent
from app.models.entities import (
    AgentExecutionLog,
    Assessment,
    AssessmentResult,
    Company,
    DailyPersonalizedFeedback,
    HistoricalProgress,
    ModelPrediction,
    ShapLimeExplanation,
    SkillGapAnalysis,
    Student,
    StudentProfile,
    StudentSkillProfile,
    TopicWiseMark,
)


def serialize_student_summary(db: Session, student: Student) -> Dict[str, Any]:
    profile: Optional[StudentProfile] = student.profile
    results = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.student_id == student.id)
        .order_by(AssessmentResult.assessment_date.desc(), AssessmentResult.id.desc())
        .all()
    )
    latest_result = results[0] if results else None
    latest_fb = None
    if latest_result:
        latest_fb = (
            db.query(DailyPersonalizedFeedback)
            .filter(
                DailyPersonalizedFeedback.assessment_result_id == latest_result.id,
                DailyPersonalizedFeedback.is_active.is_(True),
            )
            .first()
        )
    latest_hist = None
    if latest_result:
        latest_hist = (
            db.query(HistoricalProgress)
            .filter(HistoricalProgress.assessment_result_id == latest_result.id)
            .first()
        )
    avg_pct = (
        round(sum(float(r.percentage) for r in results) / len(results), 2)
        if results
        else 0.0
    )

    return {
        "id": student.id,
        "student_code": student.student_code,
        "register_number": student.register_number,
        "full_name": student.full_name,
        "department": student.department,
        "year_of_study": student.year_of_study,
        "email": student.email,
        "cgpa": float(profile.cgpa) if profile else 0.0,
        "technical_skills": profile.technical_skills if profile else [],
        "programming_languages": profile.programming_languages if profile else [],
        "projects": profile.projects if profile else [],
        "internships": profile.internships if profile else [],
        "certifications": profile.certifications if profile else [],
        "aptitude_score": float(profile.aptitude_score) if profile else 50.0,
        "communication_score": float(profile.communication_score) if profile else 50.0,
        "skill_levels": [
            {
                "skill_name": sp.skill_name,
                "category": sp.category,
                "current_level": float(sp.current_level),
                "source": sp.source,
            }
            for sp in student.skill_profiles
        ],
        "assessments_count": len(results),
        "average_percentage": avg_pct,
        "latest_assessment": {
            "result_id": latest_result.id,
            "assessment_id": latest_result.assessment_id,
            "assessment_name": latest_result.assessment.name if latest_result.assessment else "",
            "assessment_date": str(latest_result.assessment_date),
            "obtained_marks": latest_result.obtained_marks,
            "max_marks": latest_result.max_marks,
            "percentage": latest_result.percentage,
            "trend": latest_hist.trend if latest_hist else "initial",
            "delta_percentage": latest_hist.delta_percentage if latest_hist else None,
        }
        if latest_result
        else None,
        "latest_feedback": {
            "line_1": latest_fb.line_1,
            "line_2": latest_fb.line_2,
            "full_feedback": latest_fb.full_feedback,
            "recommendations": latest_fb.recommendations_json,
            "version": latest_fb.version,
        }
        if latest_fb
        else None,
        "created_at": student.created_at.isoformat(),
        "updated_at": student.updated_at.isoformat(),
    }


def get_student_full_progress(
    db: Session,
    student_id: int,
    company_id: Optional[int] = None,
    include_internal_readiness: bool = False,
) -> Dict[str, Any]:
    """
    Build complete chronological progress, assessment records, topic breakdowns,
    skill-wise trends, company skill gap analysis, and feedback history.
    Note: Low/Medium/High readiness labels are excluded unless include_internal_readiness=True
    (for placement team / research analytics only; never shown in student feedback).
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError("Student not found.")

    summary = serialize_student_summary(db, student)

    results = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.student_id == student_id)
        .order_by(AssessmentResult.assessment_date.asc(), AssessmentResult.id.asc())
        .all()
    )

    assessments_timeline: List[Dict[str, Any]] = []
    topic_performance_agg: Dict[str, List[float]] = {}

    for r in results:
        assessment = db.query(Assessment).filter(Assessment.id == r.assessment_id).first()
        topics = (
            db.query(TopicWiseMark)
            .filter(TopicWiseMark.assessment_result_id == r.id)
            .all()
        )
        fb = (
            db.query(DailyPersonalizedFeedback)
            .filter(
                DailyPersonalizedFeedback.assessment_result_id == r.id,
                DailyPersonalizedFeedback.is_active.is_(True),
            )
            .first()
        )
        fb_history = (
            db.query(DailyPersonalizedFeedback)
            .filter(DailyPersonalizedFeedback.assessment_result_id == r.id)
            .order_by(DailyPersonalizedFeedback.version.desc())
            .all()
        )
        hist = (
            db.query(HistoricalProgress)
            .filter(HistoricalProgress.assessment_result_id == r.id)
            .first()
        )
        gap_row = (
            db.query(SkillGapAnalysis)
            .filter(SkillGapAnalysis.assessment_result_id == r.id)
            .order_by(SkillGapAnalysis.id.desc())
            .first()
        )

        topic_list = []
        for t in topics:
            topic_list.append(
                {
                    "topic_name": t.topic_name,
                    "mapped_skill": t.mapped_skill,
                    "obtained_marks": t.obtained_marks,
                    "max_marks": t.max_marks,
                    "percentage": t.percentage,
                }
            )
            topic_performance_agg.setdefault(t.topic_name, []).append(float(t.percentage))

        item: Dict[str, Any] = {
            "result_id": r.id,
            "assessment_id": r.assessment_id,
            "assessment_name": assessment.name if assessment else "Assessment",
            "assessment_date": str(r.assessment_date),
            "external_platform": assessment.external_platform if assessment else None,
            "obtained_marks": r.obtained_marks,
            "max_marks": r.max_marks,
            "percentage": r.percentage,
            "has_topic_breakdown": r.has_topic_breakdown,
            "is_corrected": r.is_corrected,
            "correction_note": r.correction_note,
            "topic_marks": topic_list,
            "previous_percentage": hist.previous_percentage if hist else None,
            "delta_percentage": hist.delta_percentage if hist else None,
            "trend": hist.trend if hist else "initial",
            "skill_snapshot": hist.skill_snapshot if hist else {},
            "cosine_similarity": gap_row.cosine_similarity if gap_row else None,
            "feedback": {
                "line_1": fb.line_1,
                "line_2": fb.line_2,
                "full_feedback": fb.full_feedback,
                "recommendations": fb.recommendations_json,
                "version": fb.version,
                "audit_note": fb.audit_note,
                "created_at": fb.created_at.isoformat(),
            }
            if fb
            else None,
            "feedback_versions": [
                {
                    "version": fv.version,
                    "is_active": fv.is_active,
                    "line_1": fv.line_1,
                    "line_2": fv.line_2,
                    "audit_note": fv.audit_note,
                    "created_at": fv.created_at.isoformat(),
                }
                for fv in fb_history
            ],
        }

        if include_internal_readiness:
            pred = (
                db.query(ModelPrediction)
                .filter(ModelPrediction.assessment_result_id == r.id)
                .order_by(ModelPrediction.id.desc())
                .first()
            )
            if pred:
                exp = (
                    db.query(ShapLimeExplanation)
                    .filter(ShapLimeExplanation.model_prediction_id == pred.id)
                    .first()
                )
                item["internal_readiness"] = {
                    "model_name": pred.model_name,
                    "predicted_label": pred.predicted_label,
                    "probabilities": pred.probabilities_json,
                    "tree_votes": pred.tree_votes_json,
                    "shap_values": exp.shap_values_json if exp else [],
                    "lime_weights": exp.lime_weights_json if exp else [],
                }
        assessments_timeline.append(item)

    topic_averages = [
        {
            "topic_name": topic,
            "avg_percentage": round(sum(vals) / len(vals), 2),
            "attempts": len(vals),
        }
        for topic, vals in topic_performance_agg.items()
    ]

    # Live company-specific skill gap evaluation (non-persisting query for selected company)
    target_company_id = company_id
    if target_company_id is None:
        first_company = db.query(Company).order_by(Company.id.asc()).first()
        if first_company:
            target_company_id = first_company.id

    profile_agent = ProfileAgent()
    skill_gap_agent = SkillGapAgent()
    live_profile = profile_agent.run(
        db=db, student_id=student_id, current_result=None, update_skills_from_topics=False
    )
    live_gap = skill_gap_agent.run(
        db=db,
        profile_output=live_profile,
        company_id=target_company_id,
        persist=False,
    )

    # Latest SHAP/LIME factors (internal for placement team; or feature drivers without readiness label)
    latest_pred = (
        db.query(ModelPrediction)
        .filter(ModelPrediction.student_id == student_id)
        .order_by(ModelPrediction.id.desc())
        .first()
    )
    latest_explanation = None
    if latest_pred:
        exp = (
            db.query(ShapLimeExplanation)
            .filter(ShapLimeExplanation.model_prediction_id == latest_pred.id)
            .first()
        )
        if exp:
            latest_explanation = {
                "shap_values": exp.shap_values_json,
                "lime_weights": exp.lime_weights_json,
                "top_positive_factors": exp.top_positive_factors,
                "top_negative_factors": exp.top_negative_factors,
            }
            if include_internal_readiness:
                latest_explanation["predicted_label"] = latest_pred.predicted_label
                latest_explanation["probabilities"] = latest_pred.probabilities_json
                latest_explanation["tree_votes"] = latest_pred.tree_votes_json

    agent_logs = []
    if include_internal_readiness:
        logs = (
            db.query(AgentExecutionLog)
            .filter(AgentExecutionLog.student_id == student_id)
            .order_by(AgentExecutionLog.id.desc())
            .limit(30)
            .all()
        )
        agent_logs = [
            {
                "trace_id": l.trace_id,
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "duration_ms": l.duration_ms,
                "input_summary": l.input_summary,
                "output_summary": l.output_summary,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]

    return {
        "student": summary,
        "assessments": assessments_timeline,
        "topic_averages": topic_averages,
        "company_skill_gap": live_gap,
        "explainability": latest_explanation,
        "agent_logs": agent_logs if include_internal_readiness else [],
    }
