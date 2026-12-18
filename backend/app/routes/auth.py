from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import User
from app.schemas.schemas import LoginRequest, StudentLoginRequest, TokenResponse, UserSummary
from app.utils.security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _build_user_summary(user: User) -> UserSummary:
    if user.role == "student" and user.student:
        return UserSummary(
            id=user.id,
            email=user.email,
            role=user.role,
            full_name=user.student.full_name,
            student_id=user.student.id,
            register_number=user.student.register_number,
            student_code=user.student.student_code,
            department=user.student.department,
        )
    member = user.placement_member
    return UserSummary(
        id=user.id,
        email=user.email,
        role=user.role,
        full_name=member.full_name if member else "Placement Coordinator",
        department=member.department if member else "Training & Placement Cell",
        designation=member.designation if member else "Placement Officer",
    )


@router.post("/login/college", response_model=TokenResponse)
def login_college(payload: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter(User.email == payload.email.strip().lower(), User.is_active.is_(True))
        .first()
    )
    if not user or user.role != "placement_team" or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid College Placement Team credentials.",
        )
    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenResponse(access_token=token, user=_build_user_summary(user))


@router.post("/login/student", response_model=TokenResponse)
def login_student(payload: StudentLoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter(User.email == payload.email.strip().lower(), User.is_active.is_(True))
        .first()
    )
    if (
        not user
        or user.role != "student"
        or not user.student
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Student login credentials.",
        )
    token = create_access_token(
        subject=str(user.id),
        role=user.role,
        extra_claims={"student_id": user.student.id},
    )
    return TokenResponse(access_token=token, user=_build_user_summary(user))


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return _build_user_summary(current_user)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    return {"status": "logged_out", "user_id": current_user.id}
