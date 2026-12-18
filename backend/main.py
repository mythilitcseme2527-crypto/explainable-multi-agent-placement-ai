from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database.seed import seed_database
from app.database.session import SessionLocal
from app.routes import auth, college, reports, research, student

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Skillora API",
    description=(
        "Improving Placement Readiness Prediction and Skill Gap Analysis Using an "
        "Explainable Multi-Agent AI Framework in Comparison with Traditional Machine Learning Models."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(college.router)
app.include_router(reports.router)
app.include_router(student.router)
app.include_router(research.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "tagline": "Discover Skills. Bridge Gaps. Achieve Placements.",
    }
