"""
Header-driven Demo Student Dataset Importer for Skillora.

Rules:
- Requires an explicit CSV/Excel file with named column headers.
- Never guesses column meanings from positional indices.
- Preserves all original dataset values (CGPA, department, placement outcome, salary, etc.)
  and keeps original placement outcomes strictly separate from Skillora daily assessments.
- Assigns unique Tamil demo student names, unique student codes, unique register numbers,
  and valid @gmail.com demo email addresses.
"""

from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entities import (
    Student,
    StudentProfile,
    StudentSkillProfile,
    User,
)
from app.utils.security import hash_password, validate_allowed_email

TAMIL_DEMO_NAMES: List[str] = [
    "Mythili", "Sakthi", "Sabari", "Sanjay", "Manikandan",
    "Ragu", "Karthik", "Priya", "Kavya", "Harish",
    "Nivetha", "Aravind", "Divya", "Vignesh", "Swetha",
    "Naveen", "Deepika", "Praveen", "Abinaya", "Dinesh",
    "Kavin", "Keerthana", "Surya", "Pavithra", "Gokul",
    "Janani", "Bala", "Monisha", "Sathish", "Anitha",
    "Vasanth", "Nandhini", "Ragul", "Harini", "Yogesh",
    "Ishwarya", "Prakash", "Varshini", "Ashwin", "Madhumitha",
    "Saran", "Soundarya", "Vishal", "Gayathri", "Lokesh",
    "Ramya", "Tamilarasan", "Bhavani", "Selvam", "Dhivya",
    "Muthu", "Aishwarya", "Karthikeyan", "Subiksha", "Senthil",
]


def import_labeled_demo_dataset(
    db: Session,
    file_path: Path,
    column_mapping: Dict[str, str] | None = None,
    default_password: str = "Student@2026",
) -> Dict[str, Any]:
    """
    Import a student placement dataset that includes explicit column headers.
    column_mapping maps logical Skillora fields (e.g. 'cgpa', 'department', 'age',
    'gender', 'college_tier', 'placement_outcome', 'salary', 'aptitude_score',
    'communication_score') to exact header names in the uploaded file.
    """
    ext = file_path.suffix.lower()
    if ext == ".csv":
        df = pd.read_csv(file_path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Unsupported dataset format. Please provide a .csv, .xlsx, or .xls file.")

    if df.empty:
        raise ValueError("The dataset file is empty.")

    # Verify the file actually has named headers rather than purely numeric/unnamed columns
    unnamed_or_numeric = [
        str(c) for c in df.columns if str(c).startswith("Unnamed:") or str(c).strip().isdigit()
    ]
    if len(unnamed_or_numeric) == len(df.columns):
        raise ValueError(
            "Dataset is missing column headers. Please provide the CSV/Excel file with its original column names."
        )

    cols_lower = {str(c).strip().lower(): str(c) for c in df.columns}

    def resolve_col(logical_key: str, aliases: List[str]) -> str | None:
        if column_mapping and logical_key in column_mapping:
            target = column_mapping[logical_key]
            if target in df.columns:
                return target
            if target.lower() in cols_lower:
                return cols_lower[target.lower()]
        for a in aliases:
            if a.lower() in cols_lower:
                return cols_lower[a.lower()]
        return None

    cgpa_col = resolve_col("cgpa", ["cgpa", "gpa"])
    dept_col = resolve_col("department", ["department", "dept", "branch", "stream"])
    age_col = resolve_col("age", ["age"])
    gender_col = resolve_col("gender", ["gender", "sex"])
    tier_col = resolve_col("college_tier", ["college_tier", "tier", "college tier"])
    outcome_col = resolve_col("placement_outcome", ["placement_outcome", "placed", "placement_status", "status", "placement"])
    salary_col = resolve_col("salary", ["salary", "ctc", "package"])
    apt_col = resolve_col("aptitude_score", ["aptitude_score", "aptitude", "aptitude_marks"])
    comm_col = resolve_col("communication_score", ["communication_score", "communication", "soft_skills"])

    if not cgpa_col and not dept_col:
        raise ValueError(
            f"Could not find expected named headers (found: {list(df.columns)}). "
            "Please supply explicit column_mapping or original headers."
        )

    pw_hash = hash_password(default_password)
    next_id_num = (db.query(func.max(Student.id)).scalar() or 0) + 1
    imported = []

    for idx, row in df.iterrows():
        base_name = TAMIL_DEMO_NAMES[idx % len(TAMIL_DEMO_NAMES)]
        suffix = f" {idx // len(TAMIL_DEMO_NAMES) + 1}" if idx >= len(TAMIL_DEMO_NAMES) else ""
        full_name = f"{base_name}{suffix}"

        reg_no = f"22DM{idx + 1:03d}"
        while db.query(Student).filter(Student.register_number == reg_no).first():
            next_id_num += 1
            reg_no = f"22DM{next_id_num:03d}"

        student_code = f"SKL-DEMO-{idx + 1:03d}"
        while db.query(Student).filter(Student.student_code == student_code).first():
            next_id_num += 1
            student_code = f"SKL-DEMO-{next_id_num:03d}"

        email_slug = base_name.lower()
        email_candidate = f"{email_slug}.demo{idx + 1}@gmail.com"
        email_clean = validate_allowed_email(email_candidate)

        if db.query(User).filter(User.email == email_clean).first():
            email_clean = validate_allowed_email(f"{email_slug}.demo{idx + 1}_{next_id_num}@gmail.com")

        # Preserve original attributes verbatim
        raw_attrs = {
            str(col): (None if pd.isna(row[col]) else row[col].item() if hasattr(row[col], "item") else row[col])
            for col in df.columns
        }

        cgpa_val = float(row[cgpa_col]) if cgpa_col and not pd.isna(row[cgpa_col]) else 0.0
        dept_val = str(row[dept_col]).strip() if dept_col and not pd.isna(row[dept_col]) else "Computer Science"
        age_val = int(row[age_col]) if age_col and not pd.isna(row[age_col]) else None
        gender_val = str(row[gender_col]).strip() if gender_col and not pd.isna(row[gender_col]) else None
        tier_val = str(row[tier_col]).strip() if tier_col and not pd.isna(row[tier_col]) else None
        outcome_val = str(row[outcome_col]).strip() if outcome_col and not pd.isna(row[outcome_col]) else None
        salary_val = float(row[salary_col]) if salary_col and not pd.isna(row[salary_col]) else None
        apt_val = float(row[apt_col]) if apt_col and not pd.isna(row[apt_col]) else 60.0
        comm_val = float(row[comm_col]) if comm_col and not pd.isna(row[comm_col]) else 60.0

        user = User(email=email_clean, password_hash=pw_hash, role="student", is_active=True)
        db.add(user)
        db.flush()

        student = Student(
            user_id=user.id,
            student_code=student_code,
            register_number=reg_no,
            full_name=full_name,
            department=dept_val,
            year_of_study=4,
            email=email_clean,
        )
        db.add(student)
        db.flush()

        db.add(
            StudentProfile(
                student_id=student.id,
                cgpa=cgpa_val,
                technical_skills=[],
                programming_languages=[],
                projects=[],
                internships=[],
                certifications=[],
                aptitude_score=min(100.0, max(0.0, apt_val)),
                communication_score=min(100.0, max(0.0, comm_val)),
                is_demo_dataset_record=True,
                age=age_val,
                gender=gender_val,
                college_tier=tier_val,
                original_placement_outcome=outcome_val,
                original_salary=salary_val,
                original_dataset_attributes=raw_attrs,
            )
        )
        db.add(
            StudentSkillProfile(
                student_id=student.id,
                skill_name="Aptitude",
                category="aptitude",
                current_level=min(100.0, max(0.0, apt_val)),
                source="demo_dataset",
            )
        )
        db.add(
            StudentSkillProfile(
                student_id=student.id,
                skill_name="Communication",
                category="communication",
                current_level=min(100.0, max(0.0, comm_val)),
                source="demo_dataset",
            )
        )
        imported.append(
            {
                "student_code": student_code,
                "register_number": reg_no,
                "full_name": full_name,
                "email": email_clean,
                "department": dept_val,
                "cgpa": cgpa_val,
                "original_placement_outcome": outcome_val,
            }
        )

    db.commit()
    return {
        "status": "imported",
        "imported_count": len(imported),
        "is_demo_dataset": True,
        "columns_detected": list(df.columns),
        "sample_records": imported[:10],
    }
