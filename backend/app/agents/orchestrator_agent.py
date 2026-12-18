import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import run_logged_agent_step
from app.agents.profile_agent import ProfileAgent
from app.agents.readiness_agent import ReadinessAgent
from app.agents.recommendation_agent import RecommendationAgent
from app.agents.skill_gap_agent import SkillGapAgent
from app.models.entities import AgentExecutionLog, AssessmentResult


class OrchestratorAgent:
    """
    Agent 5: Coordinates the sequential execution of:
      1. ProfileAgent
      2. SkillGapAgent
      3. ReadinessAgent
      4. RecommendationAgent
    Collects outputs, handles errors, and stores traceable AgentExecutionLog records.
    """

    name = "OrchestratorAgent"

    def __init__(self) -> None:
        self.profile_agent = ProfileAgent()
        self.skill_gap_agent = SkillGapAgent()
        self.readiness_agent = ReadinessAgent()
        self.recommendation_agent = RecommendationAgent()

    def run_student_pipeline(
        self,
        db: Session,
        student_id: int,
        assessment_result: AssessmentResult,
        company_id: Optional[int] = None,
        custom_requirements: Optional[List[Dict[str, Any]]] = None,
        company_name_override: Optional[str] = None,
        audit_note: Optional[str] = None,
        update_skills_from_topics: bool = True,
    ) -> Dict[str, Any]:
        trace_id = uuid.uuid4().hex[:16]
        orchestrator_log = AgentExecutionLog(
            trace_id=trace_id,
            student_id=student_id,
            assessment_result_id=assessment_result.id,
            agent_name=self.name,
            step_order=0,
            status="started",
            input_summary={
                "student_id": student_id,
                "assessment_result_id": assessment_result.id,
                "company_id": company_id,
            },
            output_summary={},
        )
        db.add(orchestrator_log)
        db.flush()

        try:
            # Step 1: Profile Agent
            profile_out = run_logged_agent_step(
                db=db,
                trace_id=trace_id,
                agent_name=self.profile_agent.name,
                step_order=1,
                student_id=student_id,
                assessment_result_id=assessment_result.id,
                input_summary={"student_id": student_id, "update_skills": update_skills_from_topics},
                fn=lambda: self.profile_agent.run(
                    db=db,
                    student_id=student_id,
                    current_result=assessment_result,
                    update_skills_from_topics=update_skills_from_topics,
                ),
            )

            # Step 2: Skill-Gap Agent
            skill_gap_out = run_logged_agent_step(
                db=db,
                trace_id=trace_id,
                agent_name=self.skill_gap_agent.name,
                step_order=2,
                student_id=student_id,
                assessment_result_id=assessment_result.id,
                input_summary={
                    "company_id": company_id,
                    "custom_requirements_count": len(custom_requirements or []),
                },
                fn=lambda: self.skill_gap_agent.run(
                    db=db,
                    profile_output=profile_out,
                    company_id=company_id,
                    custom_requirements=custom_requirements,
                    company_name_override=company_name_override,
                    assessment_result_id=assessment_result.id,
                    persist=True,
                ),
            )

            # Step 3: Readiness Agent (Random Forest + SHAP + LIME)
            readiness_out = run_logged_agent_step(
                db=db,
                trace_id=trace_id,
                agent_name=self.readiness_agent.name,
                step_order=3,
                student_id=student_id,
                assessment_result_id=assessment_result.id,
                input_summary={"cosine_similarity": skill_gap_out.get("cosine_similarity")},
                fn=lambda: self.readiness_agent.run(
                    db=db,
                    profile_output=profile_out,
                    skill_gap_output=skill_gap_out,
                    assessment_result_id=assessment_result.id,
                    persist=True,
                ),
            )

            # Step 4: Recommendation Agent (Two-Line Personalized Feedback)
            rec_out = run_logged_agent_step(
                db=db,
                trace_id=trace_id,
                agent_name=self.recommendation_agent.name,
                step_order=4,
                student_id=student_id,
                assessment_result_id=assessment_result.id,
                input_summary={
                    "has_topic_breakdown": assessment_result.has_topic_breakdown,
                    "trend_status": profile_out.get("trend_status"),
                },
                fn=lambda: self.recommendation_agent.run(
                    db=db,
                    profile_output=profile_out,
                    skill_gap_output=skill_gap_out,
                    readiness_output=readiness_out,
                    assessment_result=assessment_result,
                    company_id=company_id,
                    audit_note=audit_note,
                    persist=True,
                ),
            )

            orchestrator_log.status = "completed"
            orchestrator_log.output_summary = {
                "trace_id": trace_id,
                "cosine_similarity": skill_gap_out.get("cosine_similarity"),
                "readiness_status": readiness_out.get("status"),
                "feedback_generated": True,
            }
            db.flush()

            return {
                "trace_id": trace_id,
                "profile": profile_out,
                "skill_gap": skill_gap_out,
                "readiness": readiness_out,
                "recommendation": rec_out,
            }
        except Exception as exc:
            orchestrator_log.status = "failed"
            orchestrator_log.error_message = str(exc)
            db.flush()
            raise
