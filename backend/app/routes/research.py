import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from app.config import get_settings
from app.ml.evaluator import get_evaluation_results, train_and_evaluate_models
from app.models.entities import User
from app.utils.security import require_placement_team

router = APIRouter(prefix="/api/research", tags=["Research Evaluation"])
settings = get_settings()


@router.get("/evaluation")
def get_research_evaluation(
    current_user: User = Depends(require_placement_team),
):
    return get_evaluation_results()


@router.post("/train")
def train_research_models(
    use_synthetic_demo: bool = Form(default=True),
    random_seed: int = Form(default=42),
    dataset_file: UploadFile | None = File(default=None),
    current_user: User = Depends(require_placement_team),
):
    dataset_path = None
    if dataset_file is not None and dataset_file.filename:
        ext = Path(dataset_file.filename).suffix.lower()
        if ext != ".csv":
            raise HTTPException(
                status_code=400,
                detail="Research evaluation dataset must be a .csv file with a valid 'readiness_label' column.",
            )
        dest_dir = Path(settings.DATASET_DIR) / "uploaded"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / f"{uuid.uuid4().hex[:8]}_{Path(dataset_file.filename).name}"
        dest_path.write_bytes(dataset_file.file.read())
        dataset_path = dest_path
        use_synthetic_demo = False

    try:
        return train_and_evaluate_models(
            dataset_path=dataset_path,
            use_synthetic_demo=use_synthetic_demo,
            random_seed=random_seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
