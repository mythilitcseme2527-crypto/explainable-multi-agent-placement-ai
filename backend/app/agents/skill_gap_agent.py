from typing import Any, Dict, List, Optional
import numpy as np
from sqlalchemy.orm import Session
from app.models.entities import Company, CompanyRequirement, SkillGapAnalysis


class SkillGapAgent:
    """
    Agent 2: Compares student skill vector S against company requirement vector R.
    Computes G(i) = R(i) - S(i) and Cosine Similarity CS = (S · R) / (|S| * |R|).
    Keeps Cosine Similarity strictly separate from proficiency percentages.
    """

    name = "SkillGapAgent"

    def run(
        self,
        db: Session,
        profile_output: Dict[str, Any],
        company_id: Optional[int] = None,
        custom_requirements: Optional[List[Dict[str, Any]]] = None,
        company_name_override: Optional[str] = None,
        assessment_result_id: Optional[int] = None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        req_items: List[Dict[str, Any]] = []
        company_name = company_name_override or "Target Placement Requirements"
        company_expectations = None

        if company_id is not None:
            company = db.query(Company).filter(Company.id == company_id).first()
            if company:
                company_name = company.name
                company_expectations = company.expectations
                reqs = (
                    db.query(CompanyRequirement)
                    .filter(CompanyRequirement.company_id == company_id)
                    .all()
                )
                for r in reqs:
                    req_items.append(
                        {
                            "skill_name": r.skill_name,
                            "category": r.category,
                            "required_level": float(r.required_level),
                            "weight": float(r.weight),
                        }
                    )

        # Custom requirements passed at upload time override or supplement company table
        if custom_requirements:
            by_lower = {item["skill_name"].strip().lower(): item for item in req_items}
            for cr in custom_requirements:
                sname = cr.get("skill_name", "").strip()
                if not sname:
                    continue
                by_lower[sname.lower()] = {
                    "skill_name": sname,
                    "category": cr.get("category", "technical"),
                    "required_level": float(cr.get("required_level", 75.0)),
                    "weight": float(cr.get("weight", 1.0)),
                }
            req_items = list(by_lower.values())

        skill_map: Dict[str, Dict[str, Any]] = profile_output.get("skill_map", {})

        # Fallback if no company or custom requirements exist yet: evaluate against student's core skills at 75% benchmark
        has_explicit_requirements = len(req_items) > 0
        if not req_items:
            for s_info in skill_map.values():
                req_items.append(
                    {
                        "skill_name": s_info["skill_name"],
                        "category": s_info["category"],
                        "required_level": 75.0,
                        "weight": 1.0,
                    }
                )
            company_name = "General Placement Benchmark (No Company Selected)"

        gaps: List[Dict[str, Any]] = []
        s_vec: List[float] = []
        r_vec: List[float] = []
        skills_to_improve: List[Dict[str, Any]] = []
        skills_meeting_req: List[Dict[str, Any]] = []

        # Also check declared technical/programming strings in profile for baseline awareness
        declared_lower = {
            s.strip().lower()
            for s in (
                profile_output.get("technical_skills", [])
                + profile_output.get("programming_languages", [])
            )
        }

        for req in req_items:
            sname = req["skill_name"]
            key = sname.strip().lower()
            req_level = round(float(req["required_level"]), 2)

            if key in skill_map:
                stu_level = round(float(skill_map[key]["current_level"]), 2)
            elif key in declared_lower:
                # Skill listed in profile without granular numeric rating -> conservative baseline 55
                stu_level = 55.0
            else:
                stu_level = 0.0

            # Exact formula: G(i) = R(i) - S(i)
            gap_val = round(req_level - stu_level, 2)
            if gap_val > 0:
                status = "needs_improvement"
            elif gap_val == 0:
                status = "meets_requirement"
            else:
                status = "exceeds_requirement"

            entry = {
                "skill_name": sname,
                "category": req.get("category", "technical"),
                "required_level": req_level,
                "current_level": stu_level,
                "gap": gap_val,
                "status": status,
            }
            gaps.append(entry)
            s_vec.append(stu_level)
            r_vec.append(req_level)

            if gap_val > 0:
                skills_to_improve.append(entry)
            else:
                skills_meeting_req.append(entry)

        skills_to_improve.sort(key=lambda x: x["gap"], reverse=True)

        # Cosine Similarity: CS = (S · R) / (|S| * |R|)
        s_arr = np.array(s_vec, dtype=float)
        r_arr = np.array(r_vec, dtype=float)
        denom = float(np.linalg.norm(s_arr) * np.linalg.norm(r_arr))
        cosine_similarity = round(float(np.dot(s_arr, r_arr) / denom), 4) if denom > 0 else 0.0

        positive_gaps = [g["gap"] for g in skills_to_improve]
        avg_pos_gap = round(sum(positive_gaps) / len(positive_gaps), 2) if positive_gaps else 0.0
        meeting_ratio = round(len(skills_meeting_req) / len(gaps), 4) if gaps else 0.0

        if persist:
            analysis_row = SkillGapAnalysis(
                student_id=profile_output["student_id"],
                company_id=company_id,
                assessment_result_id=assessment_result_id,
                cosine_similarity=cosine_similarity,
                gaps_json=gaps,
                skills_to_improve=skills_to_improve,
                skills_meeting_req=skills_meeting_req,
            )
            db.add(analysis_row)
            db.flush()

        return {
            "company_id": company_id,
            "company_name": company_name,
            "company_expectations": company_expectations,
            "has_explicit_requirements": has_explicit_requirements,
            "cosine_similarity": cosine_similarity,
            "avg_positive_gap": avg_pos_gap,
            "skills_meeting_ratio": meeting_ratio,
            "gaps": gaps,
            "skills_to_improve": skills_to_improve,
            "skills_meeting_req": skills_meeting_req,
        }
