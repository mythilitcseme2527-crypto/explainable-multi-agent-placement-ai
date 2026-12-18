from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Company, StudentProfile, User
from app.services.student_service import get_student_full_progress, serialize_student_summary
from app.utils.security import require_student

router = APIRouter(prefix="/api/student", tags=["Student Portal"])


class StudentSelfProfileUpdate(BaseModel):
    projects: Optional[List[str]] = None
    internships: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    programming_languages: Optional[List[str]] = None
    technical_skills: Optional[List[str]] = None


@router.get("/dashboard")
def get_my_dashboard(
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    # Strictly scoped to current_user.student.id; never exposes readiness labels or other students
    return get_student_full_progress(
        db=db,
        student_id=current_user.student.id,
        company_id=company_id,
        include_internal_readiness=False,
    )


@router.get("/assessments")
def get_my_assessments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    data = get_student_full_progress(
        db=db,
        student_id=current_user.student.id,
        include_internal_readiness=False,
    )
    return {
        "student": {
            "register_number": data["student"]["register_number"],
            "full_name": data["student"]["full_name"],
            "department": data["student"]["department"],
        },
        "assessments": data["assessments"],
    }


@router.get("/progress")
def get_my_progress(
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    return get_student_full_progress(
        db=db,
        student_id=current_user.student.id,
        company_id=company_id,
        include_internal_readiness=False,
    )


@router.get("/companies")
def list_companies_for_student(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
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
                    "skill_name": r.skill_name,
                    "category": r.category,
                    "required_level": r.required_level,
                }
                for r in c.requirements
            ],
        }
        for c in companies
    ]


@router.get("/company-skill-gap")
def get_my_company_skill_gap(
    company_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Selected company not found.")

    data = get_student_full_progress(
        db=db,
        student_id=current_user.student.id,
        company_id=company_id,
        include_internal_readiness=False,
    )
    return {
        "company": {
            "id": company.id,
            "name": company.name,
            "role_title": company.role_title,
            "industry": company.industry,
            "expectations": company.expectations,
            "other_requirements": company.other_requirements,
        },
        "skill_gap": data["company_skill_gap"],
    }


@router.get("/profile")
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    return serialize_student_summary(db, current_user.student)


@router.put("/profile")
def update_my_profile(
    payload: StudentSelfProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
):
    """Allow student to update only authorized portfolio fields (projects, internships, certifications, skills)."""
    profile: Optional[StudentProfile] = current_user.student.profile
    if not profile:
        profile = StudentProfile(student_id=current_user.student.id)
        db.add(profile)
        db.flush()

    if payload.projects is not None:
        profile.projects = payload.projects
    if payload.internships is not None:
        profile.internships = payload.internships
    if payload.certifications is not None:
        profile.certifications = payload.certifications
    if payload.programming_languages is not None:
        profile.programming_languages = payload.programming_languages
    if payload.technical_skills is not None:
        profile.technical_skills = payload.technical_skills

    db.commit()
    db.refresh(current_user.student)
    return serialize_student_summary(db, current_user.student)
