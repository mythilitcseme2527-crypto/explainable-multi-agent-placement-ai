from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import (
    AssessmentResult,
    HistoricalProgress,
    Student,
    StudentProfile,
    StudentSkillProfile,
    TopicWiseMark,
)


class ProfileAgent:
    """Agent 1: Retrieves student academic, skill, and historical assessment context."""

    name = "ProfileAgent"

    def run(
        self,
        db: Session,
        student_id: int,
        current_result: Optional[AssessmentResult] = None,
        update_skills_from_topics: bool = True,
    ) -> Dict[str, Any]:
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            raise ValueError(f"Student id={student_id} not found.")

        profile: Optional[StudentProfile] = (
            db.query(StudentProfile).filter(StudentProfile.student_id == student_id).first()
        )
        skill_rows: List[StudentSkillProfile] = (
            db.query(StudentSkillProfile)
            .filter(StudentSkillProfile.student_id == student_id)
            .all()
        )

        # If current assessment has actual topic-wise marks, update corresponding verified skill levels
        if update_skills_from_topics and current_result and current_result.has_topic_breakdown:
            topic_marks = (
                db.query(TopicWiseMark)
                .filter(TopicWiseMark.assessment_result_id == current_result.id)
                .all()
            )
            skill_by_lower = {s.skill_name.strip().lower(): s for s in skill_rows}
            for tm in topic_marks:
                key = tm.mapped_skill.strip().lower()
                if key in skill_by_lower:
                    existing = skill_by_lower[key]
                    # Blend prior skill baseline with verified topic mark (no invented scores)
                    existing.current_level = round(
                        0.60 * float(existing.current_level) + 0.40 * float(tm.percentage), 2
                    )
                    existing.source = "assessment_update"
                else:
                    new_skill = StudentSkillProfile(
                        student_id=student_id,
                        skill_name=tm.mapped_skill.strip(),
                        category="technical",
                        current_level=round(float(tm.percentage), 2),
                        source="assessment_update",
                    )
                    db.add(new_skill)
                    skill_rows.append(new_skill)
                    skill_by_lower[key] = new_skill
            db.flush()

        # Retrieve historical assessment records chronologically (never overwriting history)
        results = (
            db.query(AssessmentResult)
            .filter(AssessmentResult.student_id == student_id)
            .order_by(AssessmentResult.assessment_date.asc(), AssessmentResult.id.asc())
            .all()
        )

        percentages = [float(r.percentage) for r in results]
        latest_pct = percentages[-1] if percentages else 0.0
        avg_pct = round(sum(percentages) / len(percentages), 2) if percentages else 0.0
        prev_pct = percentages[-2] if len(percentages) >= 2 else None
        trend_delta = round(latest_pct - prev_pct, 2) if prev_pct is not None else 0.0

        if prev_pct is None:
            trend_status = "initial"
        elif trend_delta > 0.5:
            trend_status = "improved"
        elif trend_delta < -0.5:
            trend_status = "declined"
        else:
            trend_status = "unchanged"

        # Aggregate skill categories
        skill_map: Dict[str, Dict[str, Any]] = {}
        tech_vals: List[float] = []
        prog_vals: List[float] = []

        for sr in skill_rows:
            norm = sr.skill_name.strip().lower()
            skill_map[norm] = {
                "skill_name": sr.skill_name,
                "category": sr.category,
                "current_level": round(float(sr.current_level), 2),
            }
            if sr.category == "programming":
                prog_vals.append(float(sr.current_level))
            elif sr.category == "technical":
                tech_vals.append(float(sr.current_level))

        # Ensure Aptitude and Communication are represented in skill_map from StudentProfile
        aptitude_score = float(profile.aptitude_score) if profile else 50.0
        comm_score = float(profile.communication_score) if profile else 50.0
        if "aptitude" not in skill_map:
            skill_map["aptitude"] = {
                "skill_name": "Aptitude",
                "category": "aptitude",
                "current_level": round(aptitude_score, 2),
            }
        if "communication" not in skill_map:
            skill_map["communication"] = {
                "skill_name": "Communication",
                "category": "communication",
                "current_level": round(comm_score, 2),
            }

        tech_avg = round(sum(tech_vals) / len(tech_vals), 2) if tech_vals else round(avg_pct or 50.0, 2)
        prog_avg = round(sum(prog_vals) / len(prog_vals), 2) if prog_vals else round(tech_avg, 2)

        # Ensure a HistoricalProgress row exists for current_result without altering earlier rows
        if current_result:
            existing_hist = (
                db.query(HistoricalProgress)
                .filter(HistoricalProgress.assessment_result_id == current_result.id)
                .first()
            )
            skill_snapshot = {v["skill_name"]: v["current_level"] for v in skill_map.values()}
            if not existing_hist:
                db.add(
                    HistoricalProgress(
                        student_id=student_id,
                        assessment_result_id=current_result.id,
                        record_date=current_result.assessment_date,
                        marks_obtained=current_result.obtained_marks,
                        max_marks=current_result.max_marks,
                        percentage=current_result.percentage,
                        previous_percentage=prev_pct,
                        delta_percentage=trend_delta if prev_pct is not None else None,
                        trend=trend_status,
                        skill_snapshot=skill_snapshot,
                    )
                )
            else:
                existing_hist.marks_obtained = current_result.obtained_marks
                existing_hist.max_marks = current_result.max_marks
                existing_hist.percentage = current_result.percentage
                existing_hist.previous_percentage = prev_pct
                existing_hist.delta_percentage = trend_delta if prev_pct is not None else None
                existing_hist.trend = trend_status
                existing_hist.skill_snapshot = skill_snapshot
            db.flush()

        return {
            "student_id": student.id,
            "student_code": student.student_code,
            "register_number": student.register_number,
            "full_name": student.full_name,
            "department": student.department,
            "year_of_study": student.year_of_study,
            "cgpa": float(profile.cgpa) if profile else 0.0,
            "technical_skills": profile.technical_skills if profile else [],
            "programming_languages": profile.programming_languages if profile else [],
            "projects_count": len(profile.projects) if profile and profile.projects else 0,
            "internships_count": len(profile.internships) if profile and profile.internships else 0,
            "certifications_count": len(profile.certifications) if profile and profile.certifications else 0,
            "aptitude_score": round(aptitude_score, 2),
            "communication_score": round(comm_score, 2),
            "technical_skill_avg": tech_avg,
            "programming_skill_avg": prog_avg,
            "total_assessments": len(results),
            "latest_assessment_pct": round(latest_pct, 2),
            "avg_assessment_pct": avg_pct,
            "previous_assessment_pct": round(prev_pct, 2) if prev_pct is not None else None,
            "assessment_trend_delta": trend_delta,
            "trend_status": trend_status,
            "skill_map": skill_map,
        }
