from datetime import date
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Assessment, UploadedReport, User
from app.schemas.schemas import ReportConfirmRequest
from app.services.report_service import confirm_report_upload, preview_report_upload
from app.utils.security import require_placement_team

router = APIRouter(prefix="/api/reports", tags=["Report Upload"])


@router.post("/preview")
def preview_report(
    file: UploadFile = File(...),
    assessment_name: str = Form(...),
    assessment_date: date = Form(...),
    max_marks: float = Form(...),
    topics_covered: str = Form(default=""),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    topics_list: List[str] = [t.strip() for t in topics_covered.split(",") if t.strip()]
    try:
        return preview_report_upload(
            db=db,
            file=file,
            assessment_name=assessment_name,
            assessment_date=assessment_date,
            form_max_marks=max_marks,
            topics_covered=topics_list,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/confirm")
def confirm_report(
    payload: ReportConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    try:
        return confirm_report_upload(
            db=db,
            payload=payload,
            uploaded_by_user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/history")
def list_uploaded_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_placement_team),
):
    reports = (
        db.query(UploadedReport)
        .order_by(UploadedReport.created_at.desc())
        .all()
    )
    output = []
    for ur in reports:
        assm = db.query(Assessment).filter(Assessment.id == ur.assessment_id).first()
        output.append(
            {
                "id": ur.id,
                "assessment_id": ur.assessment_id,
                "assessment_name": assm.name if assm else "",
                "assessment_date": str(assm.assessment_date) if assm else "",
                "original_filename": ur.original_filename,
                "file_type": ur.file_type,
                "total_rows": ur.total_rows,
                "valid_rows": ur.valid_rows,
                "status": ur.status,
                "requirement_snapshot": ur.requirement_snapshot,
                "created_at": ur.created_at.isoformat(),
            }
        )
    return output
