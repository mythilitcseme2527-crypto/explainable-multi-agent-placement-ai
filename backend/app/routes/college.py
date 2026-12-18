import json
import uuid
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.orchestrator_agent import OrchestratorAgent
from app.agents.profile_agent import ProfileAgent
from app.agents.skill_gap_agent import SkillGapAgent
from app.database.session import get_db
from app.models.entities import (
    AgentExecutionLog,
    Assessment,
    AssessmentResult,
    AssessmentTopic,
    Company,
    CompanyRequirement,
    DailyPersonalizedFeedback,
    HistoricalProgress,
    SkillGapAnalysis,
    Student,
    StudentProfile,
    StudentSkillProfile,
    TopicWiseMark,
    UploadedReport,
    User,
)
from app.schemas.schemas import (
    AssessmentCorrectionRequest,
    AssessmentCreate,
    CompanyCreate,
    CompanyUpdate,
    StudentCreate,
    StudentUpdate,
)
from app.services.dataset_import_service import import_labeled_demo_dataset
from app.services.report_service import map_topic_to_skill
from app.services.student_service import get_student_full_progress, serialize_student_summary
from app.utils.security import hash_password, require_placement_team

router = APIRouter(prefix="/api/college", tags=["College Placement Team"])


@router.get("/dashboard")
def get_college_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    total_students = db.query(Student).count()
    total_assessments = db.query(Assessment).count()
    total_reports = db.query(UploadedReport).count()
    total_companies = db.query(Company).count()

    recent_uploads = (
        db.query(UploadedReport)
        .order_by(UploadedReport.created_at.desc())
        .limit(6)
        .all()
    )
    recent_uploads_list = []
    for ur in recent_uploads:
        assm = db.query(Assessment).filter(Assessment.id == ur.assessment_id).first()
        recent_uploads_list.append(
            {
                "id": ur.id,
                "filename": ur.original_filename,
                "file_type": ur.file_type,
                "assessment_name": assm.name if assm else "",
                "assessment_date": str(assm.assessment_date) if assm else "",
                "valid_rows": ur.valid_rows,
                "total_rows": ur.total_rows,
                "status": ur.status,
                "created_at": ur.created_at.isoformat(),
            }
        )

    # Department-wise average percentage
    dept_rows = (
        db.query(
            Student.department,
            func.count(func.distinct(Student.id)).label("student_count"),
            func.avg(AssessmentResult.percentage).label("avg_percentage"),
        )
        .outerjoin(AssessmentResult, AssessmentResult.student_id == Student.id)
        .group_by(Student.department)
        .all()
    )
    department_performance = [
        {
            "department": d.department,
            "student_count": int(d.student_count),
            "avg_percentage": round(float(d.avg_percentage), 2) if d.avg_percentage is not None else 0.0,
        }
        for d in dept_rows
    ]

    # Daily improvement trend across assessments
    daily_rows = (
        db.query(
            AssessmentResult.assessment_date,
            func.avg(AssessmentResult.percentage).label("avg_percentage"),
            func.count(AssessmentResult.id).label("submissions"),
        )
        .group_by(AssessmentResult.assessment_date)
        .order_by(AssessmentResult.assessment_date.asc())
        .all()
    )
    daily_trends = [
        {
            "date": str(r.assessment_date),
            "avg_percentage": round(float(r.avg_percentage), 2),
            "submissions": int(r.submissions),
        }
        for r in daily_rows
    ]

    # Recent student activity with 2-line feedback
    recent_results = (
        db.query(AssessmentResult)
        .order_by(AssessmentResult.created_at.desc())
        .limit(8)
        .all()
    )
    recent_activity = []
    for res in recent_results:
        fb = (
            db.query(DailyPersonalizedFeedback)
            .filter(
                DailyPersonalizedFeedback.assessment_result_id == res.id,
                DailyPersonalizedFeedback.is_active.is_(True),
            )
            .first()
        )
        hist = (
            db.query(HistoricalProgress)
            .filter(HistoricalProgress.assessment_result_id == res.id)
            .first()
        )
        recent_activity.append(
            {
                "result_id": res.id,
                "student_id": res.student_id,
                "register_number": res.student.register_number if res.student else "",
                "student_name": res.student.full_name if res.student else "",
                "assessment_name": res.assessment.name if res.assessment else "",
                "assessment_date": str(res.assessment_date),
                "obtained_marks": res.obtained_marks,
                "max_marks": res.max_marks,
                "percentage": res.percentage,
                "trend": hist.trend if hist else "initial",
                "line_1": fb.line_1 if fb else "",
                "line_2": fb.line_2 if fb else "",
            }
        )

    # Skill gap overview aggregated across latest SkillGapAnalysis per student
    gap_counter: dict = {}
    all_students = db.query(Student).all()
    for st in all_students:
        latest_gap = (
            db.query(SkillGapAnalysis)
            .filter(SkillGapAnalysis.student_id == st.id)
            .order_by(SkillGapAnalysis.id.desc())
            .first()
        )
        if latest_gap and latest_gap.gaps_json:
            for g in latest_gap.gaps_json:
                sname = g["skill_name"]
                entry = gap_counter.setdefault(
                    sname, {"skill_name": sname, "total_gap": 0.0, "students_needing_improvement": 0, "count": 0}
                )
                entry["total_gap"] += max(0.0, float(g["gap"]))
                if float(g["gap"]) > 0:
                    entry["students_needing_improvement"] += 1
                entry["count"] += 1

    skill_gap_overview = sorted(
        [
            {
                "skill_name": v["skill_name"],
                "avg_gap": round(v["total_gap"] / v["count"], 2) if v["count"] else 0.0,
                "students_needing_improvement": v["students_needing_improvement"],
            }
            for v in gap_counter.values()
        ],
        key=lambda x: x["avg_gap"],
        reverse=True,
    )

    return {
        "metrics": {
            "total_students": total_students,
            "total_assessments": total_assessments,
            "total_uploaded_reports": total_reports,
            "total_companies": total_companies,
        },
        "recent_uploads": recent_uploads_list,
        "department_performance": department_performance,
        "daily_trends": daily_trends,
        "recent_activity": recent_activity,
        "skill_gap_overview": skill_gap_overview[:8],
    }


# ---------- Student Management ----------
@router.get("/students")
def list_students(
    search: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    q = db.query(Student)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (Student.register_number.ilike(term))
            | (Student.full_name.ilike(term))
            | (Student.student_code.ilike(term))
        )
    if department:
        q = q.filter(Student.department.ilike(f"%{department.strip()}%"))
    students = q.order_by(Student.register_number.asc()).all()
    return [serialize_student_summary(db, s) for s in students]


@router.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    email_clean = payload.email.strip().lower()
    reg_clean = payload.register_number.strip().upper()

    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=400, detail="Email address is already registered.")
    if db.query(Student).filter(Student.register_number == reg_clean).first():
        raise HTTPException(status_code=400, detail="Register number already exists.")

    next_num = (db.query(func.max(Student.id)).scalar() or 0) + 1
    student_code = f"SKL-2026-{next_num:03d}"

    user = User(
        email=email_clean,
        password_hash=hash_password(payload.password),
        role="student",
        is_active=True,
    )
    db.add(user)
    db.flush()

    student = Student(
        user_id=user.id,
        student_code=student_code,
        register_number=reg_clean,
        full_name=payload.full_name.strip(),
        department=payload.department.strip(),
        year_of_study=payload.year_of_study,
        email=email_clean,
    )
    db.add(student)
    db.flush()

    db.add(
        StudentProfile(
            student_id=student.id,
            cgpa=payload.cgpa,
            technical_skills=payload.technical_skills,
            programming_languages=payload.programming_languages,
            projects=payload.projects,
            internships=payload.internships,
            certifications=payload.certifications,
            aptitude_score=payload.aptitude_score,
            communication_score=payload.communication_score,
            updated_by=current_user.id,
        )
    )

    added_skills = set()
    for sk in payload.skill_levels:
        sname = sk.skill_name.strip()
        if sname and sname.lower() not in added_skills:
            db.add(
                StudentSkillProfile(
                    student_id=student.id,
                    skill_name=sname,
                    category=sk.category,
                    current_level=sk.current_level,
                    source="profile",
                )
            )
            added_skills.add(sname.lower())

    # Ensure technical skills & programming languages have skill profile entries if not explicitly rated
    for tname in payload.technical_skills:
        if tname.strip() and tname.strip().lower() not in added_skills:
            db.add(
                StudentSkillProfile(
                    student_id=student.id,
                    skill_name=tname.strip(),
                    category="technical",
                    current_level=60.0,
                    source="profile",
                )
            )
            added_skills.add(tname.strip().lower())
    for pname in payload.programming_languages:
        if pname.strip() and pname.strip().lower() not in added_skills:
            db.add(
                StudentSkillProfile(
                    student_id=student.id,
                    skill_name=pname.strip(),
                    category="programming",
                    current_level=60.0,
                    source="profile",
                )
            )
            added_skills.add(pname.strip().lower())

    if "aptitude" not in added_skills:
        db.add(
            StudentSkillProfile(
                student_id=student.id,
                skill_name="Aptitude",
                category="aptitude",
                current_level=payload.aptitude_score,
                source="profile",
            )
        )
    if "communication" not in added_skills:
        db.add(
            StudentSkillProfile(
                student_id=student.id,
                skill_name="Communication",
                category="communication",
                current_level=payload.communication_score,
                source="profile",
            )
        )

    db.commit()
    db.refresh(student)
    return serialize_student_summary(db, student)


@router.get("/students/{student_id}")
def get_student_detail(
    student_id: int,
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    try:
        return get_student_full_progress(
            db=db,
            student_id=student_id,
            company_id=company_id,
            include_internal_readiness=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/students/{student_id}")
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    if payload.full_name is not None:
        student.full_name = payload.full_name.strip()
    if payload.department is not None:
        student.department = payload.department.strip()
    if payload.year_of_study is not None:
        student.year_of_study = payload.year_of_study
    if payload.new_password:
        student.user.password_hash = hash_password(payload.new_password)

    profile = student.profile
    if not profile:
        profile = StudentProfile(student_id=student.id, updated_by=current_user.id)
        db.add(profile)
        db.flush()

    if payload.cgpa is not None:
        profile.cgpa = payload.cgpa
    if payload.technical_skills is not None:
        profile.technical_skills = payload.technical_skills
    if payload.programming_languages is not None:
        profile.programming_languages = payload.programming_languages
    if payload.projects is not None:
        profile.projects = payload.projects
    if payload.internships is not None:
        profile.internships = payload.internships
    if payload.certifications is not None:
        profile.certifications = payload.certifications
    if payload.aptitude_score is not None:
        profile.aptitude_score = payload.aptitude_score
    if payload.communication_score is not None:
        profile.communication_score = payload.communication_score
    profile.updated_by = current_user.id

    if payload.skill_levels is not None:
        existing_map = {s.skill_name.strip().lower(): s for s in student.skill_profiles}
        for sk in payload.skill_levels:
            key = sk.skill_name.strip().lower()
            if key in existing_map:
                existing_map[key].current_level = sk.current_level
                existing_map[key].category = sk.category
                existing_map[key].source = "profile"
            else:
                db.add(
                    StudentSkillProfile(
                        student_id=student.id,
                        skill_name=sk.skill_name.strip(),
                        category=sk.category,
                        current_level=sk.current_level,
                        source="profile",
                    )
                )

    db.commit()
    db.refresh(student)
    return serialize_student_summary(db, student)


# ---------- Assessments ----------
@router.get("/assessments")
def list_assessments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    assessments = (
        db.query(Assessment)
        .order_by(Assessment.assessment_date.desc(), Assessment.id.desc())
        .all()
    )
    output = []
    for a in assessments:
        results = db.query(AssessmentResult).filter(AssessmentResult.assessment_id == a.id).all()
        avg_pct = (
            round(sum(float(r.percentage) for r in results) / len(results), 2)
            if results
            else 0.0
        )
        output.append(
            {
                "id": a.id,
                "name": a.name,
                "assessment_date": str(a.assessment_date),
                "total_marks": a.total_marks,
                "description": a.description,
                "external_platform": a.external_platform,
                "company_id": a.company_id,
                "company_name": a.company.name if a.company else None,
                "topics": [
                    {
                        "id": t.id,
                        "topic_name": t.topic_name,
                        "mapped_skill": t.mapped_skill,
                        "max_marks": t.max_marks,
                    }
                    for t in a.topics
                ],
                "submissions_count": len(results),
                "average_percentage": avg_pct,
            }
        )
    return output


@router.post("/assessments", status_code=status.HTTP_201_CREATED)
def create_assessment(
    payload: AssessmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    assessment = Assessment(
        name=payload.name.strip(),
        assessment_date=payload.assessment_date,
        total_marks=payload.total_marks,
        description=payload.description,
        external_platform=payload.external_platform,
        company_id=payload.company_id,
        created_by=current_user.id,
    )
    db.add(assessment)
    db.flush()

    for t in payload.topics:
        db.add(
            AssessmentTopic(
                assessment_id=assessment.id,
                topic_name=t.topic_name.strip(),
                mapped_skill=(t.mapped_skill or map_topic_to_skill(t.topic_name)).strip(),
                max_marks=t.max_marks,
            )
        )

    db.commit()
    db.refresh(assessment)
    return {"id": assessment.id, "name": assessment.name, "assessment_date": str(assessment.assessment_date)}


@router.get("/assessments/{assessment_id}")
def get_assessment_results(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    a = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    results = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.assessment_id == assessment_id)
        .order_by(AssessmentResult.percentage.desc())
        .all()
    )
    rows = []
    for r in results:
        fb = (
            db.query(DailyPersonalizedFeedback)
            .filter(
                DailyPersonalizedFeedback.assessment_result_id == r.id,
                DailyPersonalizedFeedback.is_active.is_(True),
            )
            .first()
        )
        topics = (
            db.query(TopicWiseMark)
            .filter(TopicWiseMark.assessment_result_id == r.id)
            .all()
        )
        rows.append(
            {
                "result_id": r.id,
                "student_id": r.student_id,
                "register_number": r.student.register_number if r.student else "",
                "student_name": r.student.full_name if r.student else "",
                "department": r.student.department if r.student else "",
                "obtained_marks": r.obtained_marks,
                "max_marks": r.max_marks,
                "percentage": r.percentage,
                "has_topic_breakdown": r.has_topic_breakdown,
                "is_corrected": r.is_corrected,
                "correction_note": r.correction_note,
                "topic_marks": [
                    {
                        "topic_name": t.topic_name,
                        "obtained_marks": t.obtained_marks,
                        "max_marks": t.max_marks,
                        "percentage": t.percentage,
                    }
                    for t in topics
                ],
                "feedback": {
                    "line_1": fb.line_1,
                    "line_2": fb.line_2,
                    "version": fb.version,
                }
                if fb
                else None,
            }
        )

    return {
        "assessment": {
            "id": a.id,
            "name": a.name,
            "assessment_date": str(a.assessment_date),
            "total_marks": a.total_marks,
            "description": a.description,
            "external_platform": a.external_platform,
            "company_name": a.company.name if a.company else None,
        },
        "results": rows,
    }


@router.put("/assessments/results/{result_id}")
def correct_assessment_result(
    result_id: int,
    payload: AssessmentCorrectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    res = db.query(AssessmentResult).filter(AssessmentResult.id == result_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Assessment result not found.")

    new_max = float(payload.max_marks or res.max_marks)
    if payload.obtained_marks > new_max:
        raise HTTPException(status_code=400, detail="Obtained marks cannot exceed maximum marks.")

    res.obtained_marks = round(float(payload.obtained_marks), 2)
    res.max_marks = round(new_max, 2)
    res.percentage = round((res.obtained_marks / new_max) * 100.0, 2)
    res.is_corrected = True
    res.correction_note = payload.correction_note.strip()

    if payload.topic_marks:
        existing_tm = {
            t.topic_name.strip().lower(): t
            for t in db.query(TopicWiseMark)
            .filter(TopicWiseMark.assessment_result_id == res.id)
            .all()
        }
        for tm_in in payload.topic_marks:
            tname = str(tm_in.get("topic_name", "")).strip()
            t_obt = float(tm_in.get("obtained_marks", 0))
            t_max = float(tm_in.get("max_marks", 10))
            t_pct = round((t_obt / t_max) * 100.0, 2) if t_max > 0 else 0.0
            if tname.lower() in existing_tm:
                obj = existing_tm[tname.lower()]
                obj.obtained_marks = t_obt
                obj.max_marks = t_max
                obj.percentage = t_pct
        res.has_topic_breakdown = True

    db.flush()

    orchestrator = OrchestratorAgent()
    target_company_id = payload.company_id or (res.assessment.company_id if res.assessment else None)
    out = orchestrator.run_student_pipeline(
        db=db,
        student_id=res.student_id,
        assessment_result=res,
        company_id=target_company_id,
        audit_note=f"Regenerated after correction: {payload.correction_note.strip()}",
        update_skills_from_topics=res.has_topic_breakdown,
    )
    db.commit()

    return {
        "status": "corrected",
        "result_id": res.id,
        "percentage": res.percentage,
        "feedback": out["recommendation"],
    }


# ---------- Companies ----------
@router.get("/companies")
def list_companies(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    companies = db.query(Company).order_by(Company.name.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "role_title": c.role_title,
            "industry": c.industry,
            "description": c.description,
            "expectations": c.expectations,
            "other_requirements": c.other_requirements,
            "requirements": [
                {
                    "id": r.id,
                    "skill_name": r.skill_name,
                    "category": r.category,
                    "required_level": r.required_level,
                    "weight": r.weight,
                }
                for r in c.requirements
            ],
        }
        for c in companies
    ]


@router.post("/companies", status_code=status.HTTP_201_CREATED)
def create_company(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    if db.query(Company).filter(Company.name.ilike(payload.name.strip())).first():
        raise HTTPException(status_code=400, detail="Company with this name already exists.")

    company = Company(
        name=payload.name.strip(),
        role_title=payload.role_title.strip(),
        industry=payload.industry.strip(),
        description=payload.description,
        expectations=payload.expectations,
        other_requirements=payload.other_requirements,
        created_by=current_user.id,
    )
    db.add(company)
    db.flush()

    seen_skills = set()
    for req in payload.requirements:
        sname = req.skill_name.strip()
        if sname and sname.lower() not in seen_skills:
            db.add(
                CompanyRequirement(
                    company_id=company.id,
                    skill_name=sname,
                    category=req.category,
                    required_level=req.required_level,
                    weight=req.weight,
                )
            )
            seen_skills.add(sname.lower())

    db.commit()
    db.refresh(company)
    return {"id": company.id, "name": company.name}


@router.put("/companies/{company_id}")
def update_company(
    company_id: int,
    payload: CompanyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    if payload.name is not None:
        company.name = payload.name.strip()
    if payload.role_title is not None:
        company.role_title = payload.role_title.strip()
    if payload.industry is not None:
        company.industry = payload.industry.strip()
    if payload.description is not None:
        company.description = payload.description
    if payload.expectations is not None:
        company.expectations = payload.expectations
    if payload.other_requirements is not None:
        company.other_requirements = payload.other_requirements

    if payload.requirements is not None:
        db.query(CompanyRequirement).filter(CompanyRequirement.company_id == company.id).delete()
        seen_skills = set()
        for req in payload.requirements:
            sname = req.skill_name.strip()
            if sname and sname.lower() not in seen_skills:
                db.add(
                    CompanyRequirement(
                        company_id=company.id,
                        skill_name=sname,
                        category=req.category,
                        required_level=req.required_level,
                        weight=req.weight,
                    )
                )
                seen_skills.add(sname.lower())

    db.commit()
    return {"status": "updated", "id": company.id}


@router.delete("/companies/{company_id}")
def delete_company(
    company_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
    db.delete(company)
    db.commit()
    return {"status": "deleted"}


# ---------- Skill Gap Analysis & Progress Monitoring ----------
@router.get("/skill-gap")
def analyze_student_company_gap(
    student_id: int = Query(...),
    company_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    profile_agent = ProfileAgent()
    skill_gap_agent = SkillGapAgent()
    try:
        profile_out = profile_agent.run(
            db=db, student_id=student_id, current_result=None, update_skills_from_topics=False
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    gap_out = skill_gap_agent.run(
        db=db, profile_output=profile_out, company_id=company_id, persist=False
    )
    return {
        "student": {
            "id": profile_out["student_id"],
            "register_number": profile_out["register_number"],
            "full_name": profile_out["full_name"],
            "department": profile_out["department"],
            "cgpa": profile_out["cgpa"],
            "latest_assessment_pct": profile_out["latest_assessment_pct"],
        },
        "skill_gap": gap_out,
    }


@router.get("/progress/overview")
def get_progress_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    students = db.query(Student).order_by(Student.register_number.asc()).all()
    improving = []
    declining = []
    steady_or_initial = []

    for st in students:
        hist = (
            db.query(HistoricalProgress)
            .filter(HistoricalProgress.student_id == st.id)
            .order_by(HistoricalProgress.record_date.desc(), HistoricalProgress.id.desc())
            .first()
        )
        fb = None
        if hist:
            fb = (
                db.query(DailyPersonalizedFeedback)
                .filter(
                    DailyPersonalizedFeedback.assessment_result_id == hist.assessment_result_id,
                    DailyPersonalizedFeedback.is_active.is_(True),
                )
                .first()
            )
        entry = {
            "student_id": st.id,
            "register_number": st.register_number,
            "full_name": st.full_name,
            "department": st.department,
            "latest_percentage": hist.percentage if hist else 0.0,
            "previous_percentage": hist.previous_percentage if hist else None,
            "delta_percentage": hist.delta_percentage if hist else None,
            "trend": hist.trend if hist else "no_assessments",
            "latest_date": str(hist.record_date) if hist else None,
            "line_1": fb.line_1 if fb else "",
            "line_2": fb.line_2 if fb else "",
        }
        if hist and hist.trend == "improved":
            improving.append(entry)
        elif hist and hist.trend == "declined":
            declining.append(entry)
        else:
            steady_or_initial.append(entry)

    return {
        "improving_students": improving,
        "declining_students": declining,
        "steady_or_initial_students": steady_or_initial,
        "all_students": improving + declining + steady_or_initial,
    }


@router.get("/agent-logs")
def get_agent_logs(
    limit: int = Query(default=40, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    logs = (
        db.query(AgentExecutionLog)
        .order_by(AgentExecutionLog.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": l.id,
            "trace_id": l.trace_id,
            "student_id": l.student_id,
            "assessment_result_id": l.assessment_result_id,
            "agent_name": l.agent_name,
            "step_order": l.step_order,
            "status": l.status,
            "duration_ms": l.duration_ms,
            "input_summary": l.input_summary,
            "output_summary": l.output_summary,
            "error_message": l.error_message,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/settings")
def get_settings_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    member = current_user.placement_member
    return {
        "profile": {
            "email": current_user.email,
            "full_name": member.full_name if member else "Placement Coordinator",
            "designation": member.designation if member else "Placement Coordinator",
            "department": member.department if member else "Training & Placement Cell",
        },
        "database_stats": {
            "users": db.query(User).count(),
            "students": db.query(Student).count(),
            "assessments": db.query(Assessment).count(),
            "assessment_results": db.query(AssessmentResult).count(),
            "uploaded_reports": db.query(UploadedReport).count(),
            "companies": db.query(Company).count(),
            "agent_logs": db.query(AgentExecutionLog).count(),
        },
    }


@router.post("/import-demo-students")
def import_demo_students_dataset(
    file: UploadFile = File(...),
    column_mapping_json: str = Form(default="{}"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    """Import a labeled student placement dataset (CSV/Excel with original column headers)."""
    ext = Path(file.filename or "dataset.csv").suffix.lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Only .csv, .xlsx, or .xls files are supported.")

    temp_dir = Path("uploads") / "demo_datasets"
    temp_dir.mkdir(parents=True, exist_ok=True)
    dest = temp_dir / f"{uuid.uuid4().hex[:8]}_{Path(file.filename or 'dataset').name}"
    dest.write_bytes(file.file.read())

    try:
        mapping = json.loads(column_mapping_json) if column_mapping_json.strip() else {}
        return import_labeled_demo_dataset(db=db, file_path=dest, column_mapping=mapping)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
