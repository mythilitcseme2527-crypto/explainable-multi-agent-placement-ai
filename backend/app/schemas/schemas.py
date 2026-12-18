from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.utils.security import validate_allowed_email


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4)


class StudentLoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=4)

    @field_validator("email")
    @classmethod
    def check_student_email(cls, v: str) -> str:
        return validate_allowed_email(v)


class UserSummary(BaseModel):
    id: int
    email: str
    role: str
    full_name: str
    student_id: Optional[int] = None
    register_number: Optional[str] = None
    student_code: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


# ---------- Students ----------
class SkillItem(BaseModel):
    skill_name: str
    category: str = "technical"  # technical, programming, aptitude, communication
    current_level: float = Field(ge=0, le=100)


class StudentCreate(BaseModel):
    register_number: str = Field(min_length=2, max_length=64)
    full_name: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=2, max_length=120)
    year_of_study: int = Field(ge=1, le=6)
    email: str
    password: str = Field(min_length=6)

    @field_validator("email")
    @classmethod
    def check_allowed_email(cls, v: str) -> str:
        return validate_allowed_email(v)
    cgpa: float = Field(ge=0.0, le=10.0, default=7.0)
    technical_skills: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    internships: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    aptitude_score: float = Field(ge=0, le=100, default=60.0)
    communication_score: float = Field(ge=0, le=100, default=60.0)
    skill_levels: List[SkillItem] = Field(default_factory=list)


class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    department: Optional[str] = None
    year_of_study: Optional[int] = Field(default=None, ge=1, le=6)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    technical_skills: Optional[List[str]] = None
    programming_languages: Optional[List[str]] = None
    projects: Optional[List[str]] = None
    internships: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    aptitude_score: Optional[float] = Field(default=None, ge=0, le=100)
    communication_score: Optional[float] = Field(default=None, ge=0, le=100)
    skill_levels: Optional[List[SkillItem]] = None
    new_password: Optional[str] = Field(default=None, min_length=6)


# ---------- Companies ----------
class CompanyRequirementItem(BaseModel):
    skill_name: str
    category: str = "technical"
    required_level: float = Field(ge=0, le=100)
    weight: float = Field(ge=0.1, le=5.0, default=1.0)


class CompanyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    role_title: str = "Software Engineer"
    industry: str = "IT & Software"
    description: Optional[str] = None
    expectations: Optional[str] = None
    other_requirements: Optional[str] = None
    requirements: List[CompanyRequirementItem] = Field(default_factory=list)


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    role_title: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    expectations: Optional[str] = None
    other_requirements: Optional[str] = None
    requirements: Optional[List[CompanyRequirementItem]] = None


# ---------- Assessments ----------
class AssessmentTopicCreate(BaseModel):
    topic_name: str
    mapped_skill: Optional[str] = None
    max_marks: Optional[float] = Field(default=None, gt=0)


class AssessmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    assessment_date: date
    total_marks: float = Field(gt=0)
    description: Optional[str] = None
    external_platform: Optional[str] = None
    company_id: Optional[int] = None
    topics: List[AssessmentTopicCreate] = Field(default_factory=list)


class AssessmentCorrectionRequest(BaseModel):
    obtained_marks: float = Field(ge=0)
    max_marks: Optional[float] = Field(default=None, gt=0)
    correction_note: str = Field(min_length=3)
    topic_marks: Optional[List[Dict[str, Any]]] = None
    company_id: Optional[int] = None


# ---------- Report Upload ----------
class PreviewRowCorrection(BaseModel):
    row_index: int
    register_number: Optional[str] = None
    student_name: Optional[str] = None
    obtained_marks: Optional[float] = None
    max_marks: Optional[float] = None
    topic_marks: Dict[str, float] = Field(default_factory=dict)
    include: bool = True


class ReportConfirmRequest(BaseModel):
    preview_token: str
    assessment_name: str
    assessment_date: date
    topics_covered: List[str] = Field(default_factory=list)
    max_marks: float = Field(gt=0)
    description: Optional[str] = None
    external_platform: Optional[str] = None
    company_id: Optional[int] = None
    custom_company_name: Optional[str] = None
    required_technical_skills: List[CompanyRequirementItem] = Field(default_factory=list)
    required_programming_languages: List[CompanyRequirementItem] = Field(default_factory=list)
    required_aptitude_level: Optional[float] = Field(default=None, ge=0, le=100)
    required_communication_level: Optional[float] = Field(default=None, ge=0, le=100)
    company_expectations: Optional[str] = None
    other_requirements: Optional[str] = None
    rows: List[PreviewRowCorrection]
