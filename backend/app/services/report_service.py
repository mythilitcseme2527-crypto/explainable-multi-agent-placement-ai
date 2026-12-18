import json
import re
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.agents.orchestrator_agent import OrchestratorAgent
from app.config import get_settings
from app.models.entities import (
    Assessment,
    AssessmentResult,
    AssessmentTopic,
    Company,
    Student,
    TopicWiseMark,
    UploadedReport,
)
from app.schemas.schemas import ReportConfirmRequest

settings = get_settings()

TOPIC_SKILL_MAP = {
    "arrays": "Arrays",
    "strings": "Strings",
    "basic programming": "Basic Programming",
    "data structures": "Data Structures",
    "dsa": "Data Structures",
    "java": "Java",
    "python": "Python",
    "c++": "C++",
    "sql": "SQL",
    "dbms": "SQL",
    "problem solving": "Problem Solving",
    "aptitude": "Aptitude",
    "quantitative aptitude": "Aptitude",
    "logical reasoning": "Aptitude",
    "communication": "Communication",
    "verbal": "Communication",
    "oop": "OOP",
    "oops": "OOP",
}


def map_topic_to_skill(topic_name: str) -> str:
    cleaned = topic_name.strip()
    return TOPIC_SKILL_MAP.get(cleaned.lower(), cleaned)


def _upload_dir() -> Path:
    p = Path(settings.UPLOAD_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _preview_dir() -> Path:
    p = _upload_dir() / "previews"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _parse_topic_header(col_name: str) -> Tuple[str, Optional[float]]:
    """
    Parse headers like 'Arrays (10)' or 'Topic: Strings [15]' into ('Arrays', 10.0).
    """
    s = str(col_name).strip()
    s = re.sub(r"^(topic[:_\s-]+)", "", s, flags=re.IGNORECASE).strip()
    m = re.match(r"^(.+?)\s*[\(\[]\s*(\d+(?:\.\d+)?)\s*[\)\]]$", s)
    if m:
        return m.group(1).strip(), float(m.group(2))
    return s, None


def _is_nan(val: Any) -> bool:
    if val is None:
        return True
    try:
        return bool(pd.isna(val))
    except Exception:
        return False


def _read_dataframe(file_path: Path, ext: str) -> pd.DataFrame:
    if ext == ".csv":
        return pd.read_csv(file_path)
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    raise ValueError("Unsupported file format. Please upload a .csv, .xlsx, or .xls file.")


def preview_report_upload(
    db: Session,
    file: UploadFile,
    assessment_name: str,
    assessment_date: date,
    form_max_marks: float,
    topics_covered: List[str],
) -> Dict[str, Any]:
    filename = file.filename or "report.csv"
    ext = Path(filename).suffix.lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise ValueError("Invalid file type. Only CSV and Excel (.xlsx, .xls) files are allowed.")

    safe_name = f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    stored_path = _upload_dir() / safe_name

    content = file.file.read()
    if not content:
        raise ValueError("Uploaded file is empty.")
    stored_path.write_bytes(content)

    try:
        df = _read_dataframe(stored_path, ext)
    except Exception as exc:
        stored_path.unlink(missing_ok=True)
        raise ValueError(f"Could not parse uploaded report: {exc}") from exc

    if df.empty:
        stored_path.unlink(missing_ok=True)
        raise ValueError("The uploaded report contains zero rows.")

    # Normalize column lookup
    cols_lower = {str(c).strip().lower(): str(c) for c in df.columns}

    reg_col = next(
        (
            cols_lower[k]
            for k in ("register_number", "reg_no", "regno", "student_id", "student_code", "roll_no")
            if k in cols_lower
        ),
        None,
    )
    name_col = next(
        (cols_lower[k] for k in ("student_name", "name", "full_name") if k in cols_lower),
        None,
    )
    score_col = next(
        (
            cols_lower[k]
            for k in ("obtained_marks", "score", "marks", "marks_obtained", "total_score", "obtained")
            if k in cols_lower
        ),
        None,
    )
    max_col = next(
        (cols_lower[k] for k in ("max_marks", "maximum_marks", "total_marks") if k in cols_lower),
        None,
    )

    reserved_cols = {c for c in (reg_col, name_col, score_col, max_col) if c is not None}

    # Detect topic columns: columns matching topics_covered or prefixed with Topic:/having (max) or numeric non-reserved columns
    known_topic_lowers = {t.strip().lower() for t in topics_covered if t.strip()}
    topic_columns: List[Dict[str, Any]] = []
    skip_meta_cols = {"email", "department", "year", "date", "assessment", "assessment_name", "remarks"}

    for raw_col in df.columns:
        col_str = str(raw_col).strip()
        if raw_col in reserved_cols or col_str.lower() in skip_meta_cols:
            continue
        if col_str.lower().endswith("_max"):
            continue
        parsed_name, parsed_max = _parse_topic_header(col_str)
        is_explicit_topic = (
            parsed_name.lower() in known_topic_lowers
            or col_str.lower().startswith("topic")
            or parsed_max is not None
            or pd.api.types.is_numeric_dtype(df[raw_col])
        )
        if is_explicit_topic:
            max_partner = cols_lower.get(f"{parsed_name.lower()}_max")
            topic_columns.append(
                {
                    "raw_col": raw_col,
                    "topic_name": parsed_name,
                    "mapped_skill": map_topic_to_skill(parsed_name),
                    "header_max": parsed_max,
                    "max_partner_col": max_partner,
                }
            )

    # Check if an assessment with exact same name & date already exists for duplicate result check
    existing_assessment = (
        db.query(Assessment)
        .filter(
            Assessment.name == assessment_name.strip(),
            Assessment.assessment_date == assessment_date,
        )
        .first()
    )
    existing_student_ids = set()
    if existing_assessment:
        existing_student_ids = {
            r.student_id
            for r in db.query(AssessmentResult.student_id)
            .filter(AssessmentResult.assessment_id == existing_assessment.id)
            .all()
        }

    # Build lookup of students by register_number and student_code (case-insensitive)
    all_students = db.query(Student).all()
    student_by_reg = {s.register_number.strip().upper(): s for s in all_students}
    student_by_code = {s.student_code.strip().upper(): s for s in all_students}

    seen_identifiers = set()
    preview_rows: List[Dict[str, Any]] = []
    valid_count = 0
    invalid_count = 0
    duplicate_count = 0

    for idx, row in df.iterrows():
        errors: List[str] = []
        reg_raw = None if not reg_col or _is_nan(row[reg_col]) else str(row[reg_col]).strip()
        name_raw = None if not name_col or _is_nan(row[name_col]) else str(row[name_col]).strip()

        matched_student: Optional[Student] = None
        if not reg_raw:
            errors.append("Missing student register number / student ID.")
        else:
            key = reg_raw.upper()
            matched_student = student_by_reg.get(key) or student_by_code.get(key)
            if not matched_student:
                errors.append(f"Student '{reg_raw}' not found in registered student records.")

        # Check duplicate within uploaded file
        is_duplicate = False
        if reg_raw:
            dup_key = reg_raw.upper()
            if dup_key in seen_identifiers:
                is_duplicate = True
                errors.append(f"Duplicate entry for '{reg_raw}' inside this report.")
            seen_identifiers.add(dup_key)

        if matched_student and matched_student.id in existing_student_ids:
            is_duplicate = True
            errors.append(
                f"Result already recorded for {matched_student.register_number} on '{assessment_name}' ({assessment_date})."
            )

        # Parse marks (never invent missing marks!)
        row_max = float(form_max_marks)
        if max_col and not _is_nan(row[max_col]):
            try:
                row_max = float(row[max_col])
                if row_max <= 0:
                    errors.append("Maximum marks must be greater than 0.")
            except (ValueError, TypeError):
                errors.append("Invalid non-numeric maximum marks value.")

        obtained_val: Optional[float] = None
        if not score_col:
            errors.append("Report is missing an obtained marks / score column.")
        elif _is_nan(row[score_col]):
            errors.append("Missing obtained marks value (will not be silently assigned).")
        else:
            try:
                obtained_val = float(row[score_col])
                if obtained_val < 0:
                    errors.append("Obtained marks cannot be negative.")
                elif row_max > 0 and obtained_val > row_max:
                    errors.append(f"Obtained marks ({obtained_val}) exceed maximum marks ({row_max}).")
            except (ValueError, TypeError):
                errors.append(f"Invalid non-numeric marks '{row[score_col]}'.")

        # Parse topic-wise marks ONLY if actually present in the file
        topic_marks_dict: Dict[str, Dict[str, float]] = {}
        for tc in topic_columns:
            val = row[tc["raw_col"]]
            if _is_nan(val):
                continue
            try:
                t_obt = float(val)
            except (ValueError, TypeError):
                errors.append(f"Invalid numeric value for topic '{tc['topic_name']}'.")
                continue

            t_max = tc["header_max"]
            if tc["max_partner_col"] and not _is_nan(row[tc["max_partner_col"]]):
                try:
                    t_max = float(row[tc["max_partner_col"]])
                except (ValueError, TypeError):
                    pass
            if t_max is None or t_max <= 0:
                # Default topic max if unspecified: equal share only if total topic count divides cleanly, else 10 or row_max
                t_max = max(10.0, t_obt) if len(topic_columns) > 1 else row_max

            if t_obt < 0 or t_obt > t_max:
                errors.append(
                    f"Topic '{tc['topic_name']}' marks ({t_obt}) out of range 0..{t_max}."
                )
            else:
                topic_marks_dict[tc["topic_name"]] = {
                    "obtained_marks": round(t_obt, 2),
                    "max_marks": round(float(t_max), 2),
                    "mapped_skill": tc["mapped_skill"],
                }

        if is_duplicate:
            row_status = "duplicate"
            duplicate_count += 1
        elif errors:
            row_status = "invalid"
            invalid_count += 1
        else:
            row_status = "valid"
            valid_count += 1

        pct = (
            round((obtained_val / row_max) * 100.0, 2)
            if obtained_val is not None and row_max > 0 and obtained_val <= row_max
            else None
        )

        preview_rows.append(
            {
                "row_index": int(idx) + 1,
                "register_number": reg_raw or "",
                "student_name": matched_student.full_name if matched_student else (name_raw or ""),
                "matched_student_id": matched_student.id if matched_student else None,
                "department": matched_student.department if matched_student else None,
                "obtained_marks": obtained_val,
                "max_marks": row_max,
                "percentage": pct,
                "topic_marks": {k: v["obtained_marks"] for k, v in topic_marks_dict.items()},
                "topic_details": topic_marks_dict,
                "status": row_status,
                "errors": errors,
                "include": row_status == "valid",
            }
        )

    preview_token = uuid.uuid4().hex
    meta_payload = {
        "preview_token": preview_token,
        "original_filename": filename,
        "stored_path": str(stored_path),
        "file_type": ext.lstrip("."),
        "detected_topics": [
            {
                "topic_name": tc["topic_name"],
                "mapped_skill": tc["mapped_skill"],
                "header_max": tc["header_max"],
            }
            for tc in topic_columns
        ],
        "topic_max_lookup": {
            tc["topic_name"]: tc["header_max"] for tc in topic_columns if tc["header_max"]
        },
        "total_rows": len(preview_rows),
    }
    (_preview_dir() / f"{preview_token}.json").write_text(
        json.dumps(meta_payload, indent=2), encoding="utf-8"
    )

    return {
        "preview_token": preview_token,
        "filename": filename,
        "file_type": ext.lstrip("."),
        "total_rows": len(preview_rows),
        "valid_rows": valid_count,
        "invalid_rows": invalid_count,
        "duplicate_rows": duplicate_count,
        "has_topic_breakdown": len(topic_columns) > 0,
        "detected_topics": meta_payload["detected_topics"],
        "rows": preview_rows,
    }


def confirm_report_upload(
    db: Session,
    payload: ReportConfirmRequest,
    uploaded_by_user_id: int,
) -> Dict[str, Any]:
    preview_file = _preview_dir() / f"{payload.preview_token}.json"
    if not preview_file.exists():
        raise ValueError("Preview session expired or invalid. Please re-upload the report.")

    meta = json.loads(preview_file.read_text(encoding="utf-8"))

    # Build combined custom placement requirements entered by placement team
    custom_reqs: List[Dict[str, Any]] = []
    for item in payload.required_technical_skills:
        custom_reqs.append(item.model_dump())
    for item in payload.required_programming_languages:
        d = item.model_dump()
        d["category"] = "programming"
        custom_reqs.append(d)
    if payload.required_aptitude_level is not None:
        custom_reqs.append(
            {
                "skill_name": "Aptitude",
                "category": "aptitude",
                "required_level": payload.required_aptitude_level,
                "weight": 1.0,
            }
        )
    if payload.required_communication_level is not None:
        custom_reqs.append(
            {
                "skill_name": "Communication",
                "category": "communication",
                "required_level": payload.required_communication_level,
                "weight": 1.0,
            }
        )

    # Resolve or create assessment record
    assessment = (
        db.query(Assessment)
        .filter(
            Assessment.name == payload.assessment_name.strip(),
            Assessment.assessment_date == payload.assessment_date,
        )
        .first()
    )
    if not assessment:
        assessment = Assessment(
            name=payload.assessment_name.strip(),
            assessment_date=payload.assessment_date,
            total_marks=payload.max_marks,
            description=payload.description,
            external_platform=payload.external_platform,
            company_id=payload.company_id,
            created_by=uploaded_by_user_id,
        )
        db.add(assessment)
        db.flush()

    # Record assessment topics (preserving existing if already added)
    existing_topics = {
        t.topic_name.strip().lower(): t
        for t in db.query(AssessmentTopic)
        .filter(AssessmentTopic.assessment_id == assessment.id)
        .all()
    }
    topic_max_lookup = meta.get("topic_max_lookup", {})
    all_topic_names = list(
        dict.fromkeys(
            [t.strip() for t in payload.topics_covered if t.strip()]
            + [dt["topic_name"] for dt in meta.get("detected_topics", [])]
        )
    )
    for tname in all_topic_names:
        if tname.lower() not in existing_topics:
            topic_obj = AssessmentTopic(
                assessment_id=assessment.id,
                topic_name=tname,
                mapped_skill=map_topic_to_skill(tname),
                max_marks=topic_max_lookup.get(tname),
            )
            db.add(topic_obj)
            db.flush()
            existing_topics[tname.lower()] = topic_obj

    company_name_override = payload.custom_company_name
    if payload.company_id and not company_name_override:
        comp = db.query(Company).filter(Company.id == payload.company_id).first()
        if comp:
            company_name_override = comp.name

    req_snapshot = {
        "company_id": payload.company_id,
        "company_name": company_name_override,
        "custom_requirements": custom_reqs,
        "company_expectations": payload.company_expectations,
        "other_requirements": payload.other_requirements,
    }

    included_rows = [r for r in payload.rows if r.include]
    if not included_rows:
        raise ValueError("No valid rows were selected for confirmation.")

    report_record = UploadedReport(
        assessment_id=assessment.id,
        company_id=payload.company_id,
        original_filename=meta["original_filename"],
        stored_path=meta["stored_path"],
        file_type=meta["file_type"],
        total_rows=meta["total_rows"],
        valid_rows=0,
        status="processing",
        requirement_snapshot=req_snapshot,
        uploaded_by=uploaded_by_user_id,
    )
    db.add(report_record)
    db.flush()

    all_students = db.query(Student).all()
    student_by_reg = {s.register_number.strip().upper(): s for s in all_students}
    student_by_code = {s.student_code.strip().upper(): s for s in all_students}

    orchestrator = OrchestratorAgent()
    processed_results: List[Dict[str, Any]] = []
    skipped_errors: List[Dict[str, Any]] = []

    for row in included_rows:
        reg_key = (row.register_number or "").strip().upper()
        student = student_by_reg.get(reg_key) or student_by_code.get(reg_key)
        if not student:
            skipped_errors.append(
                {
                    "row_index": row.row_index,
                    "register_number": row.register_number,
                    "reason": "Student register number / ID not found.",
                }
            )
            continue

        # Duplicate protection: never overwrite existing student result for the same assessment
        already_exists = (
            db.query(AssessmentResult)
            .filter(
                AssessmentResult.student_id == student.id,
                AssessmentResult.assessment_id == assessment.id,
            )
            .first()
        )
        if already_exists:
            skipped_errors.append(
                {
                    "row_index": row.row_index,
                    "register_number": student.register_number,
                    "reason": "Assessment result already exists for this student (history preserved).",
                }
            )
            continue

        if row.obtained_marks is None or row.obtained_marks < 0:
            skipped_errors.append(
                {
                    "row_index": row.row_index,
                    "register_number": student.register_number,
                    "reason": "Invalid or missing obtained marks.",
                }
            )
            continue

        row_max = float(row.max_marks or payload.max_marks)
        if row_max <= 0 or row.obtained_marks > row_max:
            skipped_errors.append(
                {
                    "row_index": row.row_index,
                    "register_number": student.register_number,
                    "reason": f"Marks {row.obtained_marks} out of valid range 0..{row_max}.",
                }
            )
            continue

        pct = round((float(row.obtained_marks) / row_max) * 100.0, 2)
        has_topics = bool(row.topic_marks)

        result_row = AssessmentResult(
            student_id=student.id,
            assessment_id=assessment.id,
            uploaded_report_id=report_record.id,
            assessment_date=payload.assessment_date,
            obtained_marks=round(float(row.obtained_marks), 2),
            max_marks=round(row_max, 2),
            percentage=pct,
            has_topic_breakdown=has_topics,
        )
        db.add(result_row)
        db.flush()

        # Store genuine topic-wise marks only when present
        if has_topics:
            for tname, t_obt in row.topic_marks.items():
                t_max = topic_max_lookup.get(tname) or max(10.0, float(t_obt))
                t_pct = round((float(t_obt) / float(t_max)) * 100.0, 2) if t_max > 0 else 0.0
                topic_obj = existing_topics.get(tname.strip().lower())
                db.add(
                    TopicWiseMark(
                        assessment_result_id=result_row.id,
                        assessment_topic_id=topic_obj.id if topic_obj else None,
                        topic_name=tname.strip(),
                        mapped_skill=map_topic_to_skill(tname),
                        obtained_marks=round(float(t_obt), 2),
                        max_marks=round(float(t_max), 2),
                        percentage=t_pct,
                    )
                )
            db.flush()

        # Execute the 5-agent workflow (Profile -> SkillGap -> Readiness -> Recommendation)
        pipeline_out = orchestrator.run_student_pipeline(
            db=db,
            student_id=student.id,
            assessment_result=result_row,
            company_id=payload.company_id,
            custom_requirements=custom_reqs,
            company_name_override=company_name_override,
            update_skills_from_topics=has_topics,
        )

        processed_results.append(
            {
                "student_id": student.id,
                "register_number": student.register_number,
                "full_name": student.full_name,
                "obtained_marks": result_row.obtained_marks,
                "max_marks": result_row.max_marks,
                "percentage": result_row.percentage,
                "cosine_similarity": pipeline_out["skill_gap"]["cosine_similarity"],
                "feedback_line_1": pipeline_out["recommendation"]["line_1"],
                "feedback_line_2": pipeline_out["recommendation"]["line_2"],
                "trace_id": pipeline_out["trace_id"],
            }
        )

    if not processed_results:
        db.rollback()
        raise ValueError(
            "No valid new student records could be imported. "
            + (skipped_errors[0]["reason"] if skipped_errors else "")
        )

    report_record.valid_rows = len(processed_results)
    report_record.status = "confirmed"
    db.commit()

    preview_file.unlink(missing_ok=True)

    return {
        "status": "success",
        "uploaded_report_id": report_record.id,
        "assessment_id": assessment.id,
        "assessment_name": assessment.name,
        "assessment_date": str(assessment.assessment_date),
        "processed_count": len(processed_results),
        "skipped_count": len(skipped_errors),
        "processed_results": processed_results,
        "skipped_errors": skipped_errors,
    }
