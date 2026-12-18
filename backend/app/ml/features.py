from typing import Dict, List

BASELINE_FEATURE_COLUMNS: List[str] = [
    "cgpa",
    "latest_assessment_pct",
    "avg_assessment_pct",
    "assessment_trend_delta",
    "technical_skill_avg",
    "programming_skill_avg",
    "aptitude_score",
    "communication_score",
    "projects_count",
    "internships_count",
    "certifications_count",
]

MULTI_AGENT_FEATURE_COLUMNS: List[str] = BASELINE_FEATURE_COLUMNS + [
    "cosine_similarity",
    "avg_positive_skill_gap",
    "skills_meeting_ratio",
]

READINESS_CLASSES: List[str] = ["Low", "Medium", "High"]

FEATURE_HUMAN_LABELS: Dict[str, str] = {
    "cgpa": "CGPA",
    "latest_assessment_pct": "Latest Assessment (%)",
    "avg_assessment_pct": "Average Assessment (%)",
    "assessment_trend_delta": "Recent Score Trend (%)",
    "technical_skill_avg": "Technical Skills Avg",
    "programming_skill_avg": "Programming Skills Avg",
    "aptitude_score": "Aptitude Score",
    "communication_score": "Communication Score",
    "projects_count": "Projects Count",
    "internships_count": "Internships Count",
    "certifications_count": "Certifications Count",
    "cosine_similarity": "Skill-Company Cosine Similarity",
    "avg_positive_skill_gap": "Avg Positive Skill Gap",
    "skills_meeting_ratio": "Company Skills Met Ratio",
}


def build_student_feature_dict(
    profile_data: Dict,
    skill_gap_data: Dict,
) -> Dict[str, float]:
    """Build exact numeric feature vector from Profile Agent and Skill-Gap Agent outputs."""
    return {
        "cgpa": float(profile_data.get("cgpa", 0.0)),
        "latest_assessment_pct": float(profile_data.get("latest_assessment_pct", 0.0)),
        "avg_assessment_pct": float(profile_data.get("avg_assessment_pct", 0.0)),
        "assessment_trend_delta": float(profile_data.get("assessment_trend_delta", 0.0)),
        "technical_skill_avg": float(profile_data.get("technical_skill_avg", 0.0)),
        "programming_skill_avg": float(profile_data.get("programming_skill_avg", 0.0)),
        "aptitude_score": float(profile_data.get("aptitude_score", 0.0)),
        "communication_score": float(profile_data.get("communication_score", 0.0)),
        "projects_count": float(profile_data.get("projects_count", 0)),
        "internships_count": float(profile_data.get("internships_count", 0)),
        "certifications_count": float(profile_data.get("certifications_count", 0)),
        "cosine_similarity": float(skill_gap_data.get("cosine_similarity", 0.0)),
        "avg_positive_skill_gap": float(skill_gap_data.get("avg_positive_gap", 0.0)),
        "skills_meeting_ratio": float(skill_gap_data.get("skills_meeting_ratio", 0.0)),
    }
