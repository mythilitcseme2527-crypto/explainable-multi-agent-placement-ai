"""
Transparent Synthetic Demo Dataset Generator for Skillora.

IMPORTANT:
This dataset is synthetic demonstration data created solely for initial application
testing, model pipeline verification, and educational demonstration.
It must always be labeled clearly as synthetic demo data and never presented
as real student outcomes or empirical research findings.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from app.ml.features import MULTI_AGENT_FEATURE_COLUMNS


def compute_transparent_demo_label(row: dict) -> str:
    """
    Documented composite rubric used strictly for synthetic demo data generation:
      Composite Index =
        0.22 * avg_assessment_pct +
        0.18 * latest_assessment_pct +
        0.15 * technical_skill_avg +
        0.15 * programming_skill_avg +
        0.10 * aptitude_score +
        0.08 * communication_score +
        0.06 * (cgpa * 10.0) +
        0.06 * (skills_meeting_ratio * 100.0)
      + small bonus for internships/projects minus penalty for large positive skill gaps.
    """
    composite = (
        0.22 * row["avg_assessment_pct"]
        + 0.18 * row["latest_assessment_pct"]
        + 0.15 * row["technical_skill_avg"]
        + 0.15 * row["programming_skill_avg"]
        + 0.10 * row["aptitude_score"]
        + 0.08 * row["communication_score"]
        + 0.06 * (row["cgpa"] * 10.0)
        + 0.06 * (row["skills_meeting_ratio"] * 100.0)
        + 1.5 * min(row["internships_count"], 3)
        + 0.8 * min(row["projects_count"], 4)
        - 0.12 * row["avg_positive_skill_gap"]
    )
    if composite >= 74.0:
        return "High"
    if composite >= 54.0:
        return "Medium"
    return "Low"


def generate_synthetic_demo_dataset(
    output_path: Path, n_samples: int = 600, seed: int = 42
) -> Path:
    rng = np.random.default_rng(seed)
    records = []

    # Generate balanced cohorts across readiness tiers with realistic variance & overlap
    tiers = ["Low", "Medium", "High"]
    for i in range(n_samples):
        cohort = tiers[i % 3]
        if cohort == "High":
            base = rng.normal(79, 8)
            cgpa = float(np.clip(rng.normal(8.4, 0.7), 5.5, 9.9))
            projects = int(rng.integers(2, 6))
            internships = int(rng.integers(1, 4))
            certs = int(rng.integers(1, 5))
        elif cohort == "Medium":
            base = rng.normal(63, 9)
            cgpa = float(np.clip(rng.normal(7.3, 0.8), 5.0, 9.3))
            projects = int(rng.integers(1, 4))
            internships = int(rng.integers(0, 2))
            certs = int(rng.integers(0, 4))
        else:
            base = rng.normal(44, 9)
            cgpa = float(np.clip(rng.normal(6.3, 0.8), 4.5, 8.5))
            projects = int(rng.integers(0, 3))
            internships = int(rng.integers(0, 1))
            certs = int(rng.integers(0, 2))

        avg_pct = float(np.clip(base + rng.normal(0, 5), 15, 98))
        trend = float(np.clip(rng.normal(2.5 if cohort == "High" else 0.0, 7.5), -25, 25))
        latest_pct = float(np.clip(avg_pct + trend * 0.6, 15, 99))
        tech_avg = float(np.clip(base + rng.normal(0, 7), 18, 98))
        prog_avg = float(np.clip(base + rng.normal(-1, 8), 15, 98))
        aptitude = float(np.clip(base + rng.normal(1, 9), 20, 98))
        comm = float(np.clip(base + rng.normal(2, 9), 25, 98))

        # Simulated company target levels around 75-82
        req_vec = np.array([78.0, 80.0, 75.0, 72.0])
        stu_vec = np.array([tech_avg, prog_avg, aptitude, comm])
        denom = float(np.linalg.norm(stu_vec) * np.linalg.norm(req_vec))
        cosine_sim = float(np.dot(stu_vec, req_vec) / denom) if denom > 0 else 0.0
        gaps = np.maximum(0.0, req_vec - stu_vec)
        avg_pos_gap = float(np.mean(gaps))
        meeting_ratio = float(np.mean(stu_vec >= req_vec))

        row = {
            "cgpa": round(cgpa, 2),
            "latest_assessment_pct": round(latest_pct, 2),
            "avg_assessment_pct": round(avg_pct, 2),
            "assessment_trend_delta": round(trend, 2),
            "technical_skill_avg": round(tech_avg, 2),
            "programming_skill_avg": round(prog_avg, 2),
            "aptitude_score": round(aptitude, 2),
            "communication_score": round(comm, 2),
            "projects_count": projects,
            "internships_count": internships,
            "certifications_count": certs,
            "cosine_similarity": round(cosine_sim, 4),
            "avg_positive_skill_gap": round(avg_pos_gap, 2),
            "skills_meeting_ratio": round(meeting_ratio, 4),
        }
        row["readiness_label"] = compute_transparent_demo_label(row)
        row["is_synthetic_demo"] = True
        records.append(row)

    df = pd.DataFrame(records, columns=MULTI_AGENT_FEATURE_COLUMNS + ["readiness_label", "is_synthetic_demo"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return output_path
