import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import (
    Assessment,
    AssessmentResult,
    DailyPersonalizedFeedback,
    TopicWiseMark,
)


_FORBIDDEN_LABEL_PATTERN = re.compile(
    r"\b(low|medium|high)\s+(readiness|placement\s+readiness|tier|level|category)\b",
    re.IGNORECASE,
)


def _sanitize_two_lines(line_1: str, line_2: str) -> tuple[str, str]:
    """Ensure strictly two non-empty lines with no Low/Medium/High readiness labels."""
    l1 = " ".join(line_1.splitlines()).strip()
    l2 = " ".join(line_2.splitlines()).strip()
    l1 = _FORBIDDEN_LABEL_PATTERN.sub("current preparation", l1)
    l2 = _FORBIDDEN_LABEL_PATTERN.sub("current preparation", l2)
    return l1, l2


class RecommendationAgent:
    """
    Agent 4: Generates EXACTLY TWO meaningful personalized feedback lines grounded in:
      1. Actual uploaded marks & percentage
      2. Topics covered & topic-wise scores (when present; never invented!)
      3. Student's verified skill profile
      4. Placement requirements entered for the assessment/company
      5. Skill gap results G(i) = R(i) - S(i)
      6. Previous assessment performance & trend
      7. Explainability contributing factors (without displaying Low/Medium/High labels)
    """

    name = "RecommendationAgent"

    def run(
        self,
        db: Session,
        profile_output: Dict[str, Any],
        skill_gap_output: Dict[str, Any],
        readiness_output: Dict[str, Any],
        assessment_result: AssessmentResult,
        company_id: Optional[int] = None,
        audit_note: Optional[str] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        assessment = (
            db.query(Assessment).filter(Assessment.id == assessment_result.assessment_id).first()
        )
        topic_marks: List[TopicWiseMark] = (
            db.query(TopicWiseMark)
            .filter(TopicWiseMark.assessment_result_id == assessment_result.id)
            .all()
        )

        assessment_name = assessment.name if assessment else "this assessment"
        pct = round(float(assessment_result.percentage), 1)
        obtained = round(float(assessment_result.obtained_marks), 1)
        max_m = round(float(assessment_result.max_marks), 1)

        trend_status = profile_output.get("trend_status", "initial")
        prev_pct = profile_output.get("previous_assessment_pct")
        delta = profile_output.get("assessment_trend_delta", 0.0)

        company_name = skill_gap_output.get("company_name", "the selected placement requirements")
        has_explicit_req = skill_gap_output.get("has_explicit_requirements", False)
        skills_to_improve = skill_gap_output.get("skills_to_improve", [])
        skills_meeting = skill_gap_output.get("skills_meeting_req", [])

        # Trend phrase strictly derived from actual historical records
        if trend_status == "improved" and prev_pct is not None:
            trend_clause = f"improving by {abs(delta):.1f}% from your previous {prev_pct:.1f}% score"
        elif trend_status == "declined" and prev_pct is not None:
            trend_clause = f"dipping by {abs(delta):.1f}% compared with your previous {prev_pct:.1f}% score"
        elif trend_status == "unchanged" and prev_pct is not None:
            trend_clause = f"staying consistent with your previous {prev_pct:.1f}% score"
        else:
            trend_clause = "establishing your baseline record"

        req_context = (
            f"{company_name} expectations"
            if has_explicit_req
            else "the entered placement benchmark"
        )

        recommendations: List[str] = []

        if assessment_result.has_topic_breakdown and topic_marks:
            sorted_topics = sorted(topic_marks, key=lambda t: float(t.percentage))
            weakest_topics = [t for t in sorted_topics if float(t.percentage) < 70.0]
            strongest_topic = sorted_topics[-1]
            weakest_topic = sorted_topics[0]

            if weakest_topics and skills_to_improve:
                weak_names = ", ".join(t.topic_name for t in weakest_topics[:2])
                top_gap = skills_to_improve[0]
                if float(strongest_topic.percentage) >= 70.0 and weakest_topic.id != strongest_topic.id:
                    line_1 = (
                        f"In {assessment_name} ({obtained}/{max_m}, {pct}%), you showed strength in {strongest_topic.topic_name} "
                        f"({strongest_topic.percentage:.0f}%) while {trend_clause}, whereas {weak_names} fell short of {req_context}."
                    )
                else:
                    line_1 = (
                        f"Your {assessment_name} score of {obtained}/{max_m} ({pct}%) is {trend_clause}, "
                        f"with {weak_names} ({weakest_topic.percentage:.0f}% in {weakest_topic.topic_name}) trailing {req_context}."
                    )
                line_2 = (
                    f"Prioritize targeted practice on {top_gap['skill_name']} "
                    f"(current {top_gap['current_level']:.0f}% vs {top_gap['required_level']:.0f}% required) "
                    f"and solve timed {weakest_topic.topic_name} problems before your next evaluation."
                )
                recommendations.append(
                    f"Close the {top_gap['gap']:.0f}% gap in {top_gap['skill_name']} through daily problem sets."
                )
                recommendations.append(
                    f"Review mistakes in {weakest_topic.topic_name} ({weakest_topic.obtained_marks:.0f}/{weakest_topic.max_marks:.0f})."
                )
            elif weakest_topics:
                weak_names = ", ".join(t.topic_name for t in weakest_topics[:2])
                line_1 = (
                    f"In {assessment_name} ({obtained}/{max_m}, {pct}%), you performed best in {strongest_topic.topic_name} "
                    f"({strongest_topic.percentage:.0f}%) while {trend_clause}, but {weak_names} need improvement for {req_context}."
                )
                line_2 = (
                    f"Dedicate your next study block to {weakest_topic.topic_name} drills and "
                    f"retest your accuracy on core {weakest_topic.mapped_skill} concepts."
                )
                recommendations.append(
                    f"Practice {weakest_topic.topic_name} problems to raise your {weakest_topic.percentage:.0f}% topic score."
                )
            else:
                # Student scored >=70% on all topics and met or nearly met requirements
                if skills_to_improve:
                    top_gap = skills_to_improve[0]
                    line_1 = (
                        f"You delivered solid topic results in {assessment_name} ({obtained}/{max_m}, {pct}%), led by "
                        f"{strongest_topic.topic_name} ({strongest_topic.percentage:.0f}%) and {trend_clause}, though {top_gap['skill_name']} still trails {req_context}."
                    )
                    line_2 = (
                        f"Build on your {strongest_topic.topic_name} momentum by raising {top_gap['skill_name']} "
                        f"from {top_gap['current_level']:.0f}% toward the {top_gap['required_level']:.0f}% target through applied exercises."
                    )
                    recommendations.append(
                        f"Focus on {top_gap['skill_name']} ({top_gap['gap']:.0f}% gap remaining for {company_name})."
                    )
                else:
                    met_names = ", ".join(s["skill_name"] for s in skills_meeting[:2]) or strongest_topic.topic_name
                    line_1 = (
                        f"Your {assessment_name} performance ({obtained}/{max_m}, {pct}%) is {trend_clause}, "
                        f"demonstrating consistent readiness across {met_names} and meeting {req_context}."
                    )
                    line_2 = (
                        f"Maintain this trajectory by tackling intermediate-to-advanced scenarios in {weakest_topic.topic_name} "
                        f"({weakest_topic.percentage:.0f}%) and timed mock rounds aligned with {company_name}."
                    )
                    recommendations.append(
                        f"Advance to timed company-level problem sets building on {met_names}."
                    )
        else:
            # Overall score ONLY in report: do NOT invent topic-wise performance!
            covered = [t.topic_name for t in assessment.topics] if assessment and assessment.topics else []
            covered_text = f" covering {', '.join(covered[:3])}" if covered else ""
            if skills_to_improve:
                top_gaps = ", ".join(
                    f"{g['skill_name']} ({g['current_level']:.0f}%/{g['required_level']:.0f}%)"
                    for g in skills_to_improve[:2]
                )
                line_1 = (
                    f"In {assessment_name}{covered_text}, you scored {obtained}/{max_m} ({pct}%), {trend_clause}; "
                    f"because the report supplied only an overall score, topic-level marks were not broken down, while your profile shows gaps in {top_gaps} for {req_context}."
                )
                line_2 = (
                    f"Focus next on bridging {skills_to_improve[0]['skill_name']} and practicing "
                    f"{covered[0] if covered else 'core assessment'} problems under timed conditions to strengthen alignment with {company_name}."
                )
                for g in skills_to_improve[:2]:
                    recommendations.append(
                        f"Raise {g['skill_name']} by {g['gap']:.0f}% to reach {company_name}'s {g['required_level']:.0f}% requirement."
                    )
            else:
                line_1 = (
                    f"You scored {obtained}/{max_m} ({pct}%) in {assessment_name}{covered_text}, {trend_clause}, "
                    f"while meeting current profile benchmarks for {req_context} (topic-level breakdown was not included in this report)."
                )
                line_2 = (
                    f"Continue timed practice across {covered[0] if covered else 'core technical topics'} and "
                    f"request topic-wise feedback in upcoming rounds to sustain your progress."
                )
                recommendations.append("Keep practicing timed mixed-topic assessments to validate topic consistency.")

        # Add SHAP/LIME-grounded recommendation if negative SHAP driver exists
        neg_factors = readiness_output.get("top_negative_factors") or []
        if neg_factors:
            top_neg = neg_factors[0]
            recommendations.append(
                f"Key model driver to improve: {top_neg['label']} (current value {top_neg['feature_value']})."
            )

        line_1, line_2 = _sanitize_two_lines(line_1, line_2)
        full_feedback = f"{line_1}\n{line_2}"

        if persist:
            # Keep previous versions intact for audit trail instead of deleting
            prior_active = (
                db.query(DailyPersonalizedFeedback)
                .filter(
                    DailyPersonalizedFeedback.assessment_result_id == assessment_result.id,
                    DailyPersonalizedFeedback.is_active.is_(True),
                )
                .all()
            )
            max_version = 0
            for prev in prior_active:
                max_version = max(max_version, prev.version)
                prev.is_active = False

            all_prev = (
                db.query(DailyPersonalizedFeedback)
                .filter(DailyPersonalizedFeedback.assessment_result_id == assessment_result.id)
                .all()
            )
            if all_prev:
                max_version = max(max_version, max(p.version for p in all_prev))

            fb = DailyPersonalizedFeedback(
                student_id=profile_output["student_id"],
                assessment_result_id=assessment_result.id,
                company_id=company_id,
                line_1=line_1,
                line_2=line_2,
                full_feedback=full_feedback,
                recommendations_json=recommendations,
                generation_method="recommendation_agent_data_driven",
                version=max_version + 1,
                is_active=True,
                audit_note=audit_note,
            )
            db.add(fb)
            db.flush()

        return {
            "line_1": line_1,
            "line_2": line_2,
            "full_feedback": full_feedback,
            "recommendations": recommendations,
            "generation_method": "recommendation_agent_data_driven",
        }
