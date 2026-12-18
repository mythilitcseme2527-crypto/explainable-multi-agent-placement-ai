from datetime import date
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.agents.orchestrator_agent import OrchestratorAgent
from app.config import get_settings
from app.database.session import Base, engine
from app.ml.dataset_generator import generate_synthetic_demo_dataset
from app.models.entities import (
    Assessment,
    AssessmentResult,
    AssessmentTopic,
    CollegePlacementMember,
    Company,
    CompanyRequirement,
    Student,
    StudentProfile,
    StudentSkillProfile,
    TopicWiseMark,
    UploadedReport,
    User,
)
from app.utils.security import hash_password

settings = get_settings()


def create_sample_upload_files() -> None:
    """Create ready-to-upload sample CSV and Excel test reports for local verification & demos."""
    sample_dir = Path(settings.DATASET_DIR) / "samples"
    sample_dir.mkdir(parents=True, exist_ok=True)

    day2_df = pd.DataFrame(
        [
            {
                "register_number": "21CS001",
                "student_name": "Arjun Nair",
                "obtained_marks": 32,
                "max_marks": 40,
                "Arrays (10)": 9,
                "Strings (10)": 6,
                "Java (10)": 8,
                "Problem Solving (10)": 9,
            },
            {
                "register_number": "21CS002",
                "student_name": "Priya Menon",
                "obtained_marks": 36,
                "max_marks": 40,
                "Arrays (10)": 9,
                "Strings (10)": 9,
                "Java (10)": 9,
                "Problem Solving (10)": 9,
            },
            {
                "register_number": "21CS003",
                "student_name": "Karthik Subramanian",
                "obtained_marks": 23,
                "max_marks": 40,
                "Arrays (10)": 7,
                "Strings (10)": 4,
                "Java (10)": 6,
                "Problem Solving (10)": 6,
            },
        ]
    )
    day2_df.to_csv(sample_dir / "day2_java_dsa_report.csv", index=False)
    day2_df.to_excel(sample_dir / "day2_java_dsa_report.xlsx", index=False)

    day3_overall_df = pd.DataFrame(
        [
            {
                "register_number": "21CS001",
                "student_name": "Arjun Nair",
                "obtained_marks": 41,
                "max_marks": 50,
            },
            {
                "register_number": "21CS002",
                "student_name": "Priya Menon",
                "obtained_marks": 45,
                "max_marks": 50,
            },
            {
                "register_number": "21CS003",
                "student_name": "Karthik Subramanian",
                "obtained_marks": 29,
                "max_marks": 50,
            },
        ]
    )
    day3_overall_df.to_csv(sample_dir / "day3_overall_only_report.csv", index=False)


def _ensure_student_profile_columns() -> None:
    """Safely add new demo-dataset metadata columns to existing SQLite databases."""
    new_cols = [
        ("is_demo_dataset_record", "BOOLEAN NOT NULL DEFAULT 0"),
        ("age", "INTEGER"),
        ("gender", "VARCHAR(32)"),
        ("college_tier", "VARCHAR(64)"),
        ("original_placement_outcome", "VARCHAR(64)"),
        ("original_salary", "FLOAT"),
        ("original_dataset_attributes", "JSON NOT NULL DEFAULT '{}'"),
    ]
    with engine.connect() as conn:
        existing = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(student_profiles)")).fetchall()
        }
        for col_name, col_def in new_cols:
            if col_name not in existing:
                conn.execute(
                    text(f"ALTER TABLE student_profiles ADD COLUMN {col_name} {col_def}")
                )
        conn.commit()


def seed_database(db: Session) -> None:
    """Initialize all tables and create initial demo accounts, companies, and Day 1 baseline."""
    Base.metadata.create_all(bind=engine)
    _ensure_student_profile_columns()
    create_sample_upload_files()

    demo_csv = Path(settings.DATASET_DIR) / "placement_synthetic_demo.csv"
    if not demo_csv.exists():
        generate_synthetic_demo_dataset(demo_csv, n_samples=600, seed=42)

    # Check if already seeded; if legacy @skillora.edu student demo emails exist, migrate to @gmail.com
    if db.query(User).count() > 0:
        legacy_map = {
            "arjun@skillora.edu": "arjun.demo@gmail.com",
            "priya@skillora.edu": "priya.demo@gmail.com",
            "karthik@skillora.edu": "karthik.demo@gmail.com",
        }
        changed = False
        for old_em, new_em in legacy_map.items():
            u = db.query(User).filter(User.email == old_em, User.role == "student").first()
            if u and not db.query(User).filter(User.email == new_em).first():
                u.email = new_em
                if u.student:
                    u.student.email = new_em
                changed = True
        if changed:
            db.commit()
        return

    # 1. Placement Team Demo Account
    pt_user = User(
        email="placement@skillora.edu",
        password_hash=hash_password("Placement@2026"),
        role="placement_team",
        is_active=True,
    )
    db.add(pt_user)
    db.flush()

    db.add(
        CollegePlacementMember(
            user_id=pt_user.id,
            full_name="Dr. Meenakshi Sundaram",
            designation="Head - Training & Placement",
            department="Training & Placement Cell",
            email="placement@skillora.edu",
        )
    )

    # 2. Sample Companies
    abc = Company(
        name="ABC Technologies",
        role_title="Associate Software Engineer",
        industry="Enterprise Software",
        description="Core product engineering role focused on Java backend services and data structures.",
        expectations="Strong command over Java, Data Structures, SQL, Aptitude, and clear technical communication.",
        other_requirements="Minimum 7.0 CGPA preferred with at least 1 full-stack or backend project.",
        created_by=pt_user.id,
    )
    novacloud = Company(
        name="NovaCloud Systems",
        role_title="Cloud & Python Developer",
        industry="Cloud Infrastructure",
        description="Distributed systems, Python automation, SQL analytics, and problem solving.",
        expectations="Consistent coding accuracy in Strings, Arrays, Python, and SQL.",
        other_requirements="Strong debugging and analytical reasoning skills.",
        created_by=pt_user.id,
    )
    db.add_all([abc, novacloud])
    db.flush()

    abc_reqs = [
        ("Java", "programming", 80.0),
        ("Data Structures", "technical", 85.0),
        ("Arrays", "technical", 80.0),
        ("Strings", "technical", 75.0),
        ("SQL", "technical", 75.0),
        ("Problem Solving", "technical", 80.0),
        ("Aptitude", "aptitude", 80.0),
        ("Communication", "communication", 70.0),
    ]
    for sname, cat, lvl in abc_reqs:
        db.add(
            CompanyRequirement(
                company_id=abc.id, skill_name=sname, category=cat, required_level=lvl, weight=1.0
            )
        )

    nova_reqs = [
        ("Python", "programming", 85.0),
        ("Data Structures", "technical", 80.0),
        ("SQL", "technical", 80.0),
        ("Problem Solving", "technical", 80.0),
        ("Aptitude", "aptitude", 75.0),
        ("Communication", "communication", 75.0),
    ]
    for sname, cat, lvl in nova_reqs:
        db.add(
            CompanyRequirement(
                company_id=novacloud.id, skill_name=sname, category=cat, required_level=lvl, weight=1.0
            )
        )
    db.flush()

    # 3. Three Demo Student Accounts (with distinct skill profiles)
    demo_students = [
        {
            "code": "SKL-2026-001",
            "reg": "21CS001",
            "name": "Arjun Nair",
            "dept": "Computer Science",
            "year": 4,
            "email": "arjun.demo@gmail.com",
            "cgpa": 8.2,
            "tech": ["Data Structures", "Arrays", "Strings", "SQL", "Problem Solving"],
            "langs": ["Java", "Python"],
            "projects": ["Smart Campus Tracker", "E-Commerce REST API"],
            "internships": ["Backend Intern at CloudNine"],
            "certs": ["Oracle Java Foundations"],
            "apt": 74.0,
            "comm": 72.0,
            "skills": [
                ("Java", "programming", 72.0),
                ("Python", "programming", 76.0),
                ("Data Structures", "technical", 75.0),
                ("Arrays", "technical", 80.0),
                ("Strings", "technical", 55.0),
                ("SQL", "technical", 74.0),
                ("Problem Solving", "technical", 70.0),
                ("Aptitude", "aptitude", 74.0),
                ("Communication", "communication", 72.0),
            ],
            "day1_topics": {"Arrays": 8.0, "Strings": 5.0, "Basic Programming": 8.0},
            "day1_total": 21.0,
        },
        {
            "code": "SKL-2026-002",
            "reg": "21CS002",
            "name": "Priya Menon",
            "dept": "Information Technology",
            "year": 4,
            "email": "priya.demo@gmail.com",
            "cgpa": 9.1,
            "tech": ["Data Structures", "Arrays", "Strings", "SQL", "Problem Solving"],
            "langs": ["Java", "Python", "C++"],
            "projects": ["Distributed Log Analyzer", "AI Resume Screener", "Hospital Portal"],
            "internships": ["SWE Intern at InfoGrid", "Cloud Intern at SkyLabs"],
            "certs": ["AWS Cloud Practitioner", "NPTEL DSA Gold"],
            "apt": 86.0,
            "comm": 84.0,
            "skills": [
                ("Java", "programming", 86.0),
                ("Python", "programming", 88.0),
                ("Data Structures", "technical", 88.0),
                ("Arrays", "technical", 90.0),
                ("Strings", "technical", 85.0),
                ("SQL", "technical", 82.0),
                ("Problem Solving", "technical", 86.0),
                ("Aptitude", "aptitude", 86.0),
                ("Communication", "communication", 84.0),
            ],
            "day1_topics": {"Arrays": 9.0, "Strings": 9.0, "Basic Programming": 9.0},
            "day1_total": 27.0,
        },
        {
            "code": "SKL-2026-003",
            "reg": "21CS003",
            "name": "Karthik Subramanian",
            "dept": "Electronics & Communication",
            "year": 4,
            "email": "karthik.demo@gmail.com",
            "cgpa": 6.8,
            "tech": ["Arrays", "Basic Programming", "SQL"],
            "langs": ["Java", "C"],
            "projects": ["IoT Weather Logger"],
            "internships": [],
            "certs": ["Basics of SQL"],
            "apt": 58.0,
            "comm": 62.0,
            "skills": [
                ("Java", "programming", 54.0),
                ("Data Structures", "technical", 48.0),
                ("Arrays", "technical", 60.0),
                ("Strings", "technical", 42.0),
                ("SQL", "technical", 58.0),
                ("Problem Solving", "technical", 50.0),
                ("Aptitude", "aptitude", 58.0),
                ("Communication", "communication", 62.0),
            ],
            "day1_topics": {"Arrays": 6.0, "Strings": 4.0, "Basic Programming": 6.0},
            "day1_total": 16.0,
        },
    ]

    created_students = []
    for ds in demo_students:
        su = User(
            email=ds["email"],
            password_hash=hash_password("Student@2026"),
            role="student",
            is_active=True,
        )
        db.add(su)
        db.flush()

        st = Student(
            user_id=su.id,
            student_code=ds["code"],
            register_number=ds["reg"],
            full_name=ds["name"],
            department=ds["dept"],
            year_of_study=ds["year"],
            email=ds["email"],
        )
        db.add(st)
        db.flush()

        db.add(
            StudentProfile(
                student_id=st.id,
                cgpa=ds["cgpa"],
                technical_skills=ds["tech"],
                programming_languages=ds["langs"],
                projects=ds["projects"],
                internships=ds["internships"],
                certifications=ds["certs"],
                aptitude_score=ds["apt"],
                communication_score=ds["comm"],
                updated_by=pt_user.id,
            )
        )

        for sname, cat, lvl in ds["skills"]:
            db.add(
                StudentSkillProfile(
                    student_id=st.id,
                    skill_name=sname,
                    category=cat,
                    current_level=lvl,
                    source="profile",
                )
            )
        created_students.append((st, ds))
    db.flush()

    # 4. Seed Day 1 Assessment baseline through the actual 5-Agent Orchestrator
    day1 = Assessment(
        name="Day 1 Assessment - Arrays & Strings Fundamentals",
        assessment_date=date(2026, 12, 16),
        total_marks=30.0,
        description="Baseline assessment covering Arrays, Strings, and Basic Programming.",
        external_platform="HackerRank (Demo Seed)",
        company_id=abc.id,
        created_by=pt_user.id,
    )
    db.add(day1)
    db.flush()

    topic_objs = {}
    for tname, mapped in [
        ("Arrays", "Arrays"),
        ("Strings", "Strings"),
        ("Basic Programming", "Basic Programming"),
    ]:
        tobj = AssessmentTopic(
            assessment_id=day1.id, topic_name=tname, mapped_skill=mapped, max_marks=10.0
        )
        db.add(tobj)
        db.flush()
        topic_objs[tname] = tobj

    seed_report = UploadedReport(
        assessment_id=day1.id,
        company_id=abc.id,
        original_filename="day1_demo_baseline.csv",
        stored_path="seed://day1_demo_baseline.csv",
        file_type="csv",
        total_rows=len(created_students),
        valid_rows=len(created_students),
        status="confirmed",
        requirement_snapshot={"company_id": abc.id, "company_name": abc.name, "is_demo_seed": True},
        uploaded_by=pt_user.id,
    )
    db.add(seed_report)
    db.flush()

    orchestrator = OrchestratorAgent()
    for st, ds in created_students:
        obt = ds["day1_total"]
        pct = round((obt / 30.0) * 100.0, 2)
        res = AssessmentResult(
            student_id=st.id,
            assessment_id=day1.id,
            uploaded_report_id=seed_report.id,
            assessment_date=day1.assessment_date,
            obtained_marks=obt,
            max_marks=30.0,
            percentage=pct,
            has_topic_breakdown=True,
        )
        db.add(res)
        db.flush()

        for tname, tobt in ds["day1_topics"].items():
            db.add(
                TopicWiseMark(
                    assessment_result_id=res.id,
                    assessment_topic_id=topic_objs[tname].id,
                    topic_name=tname,
                    mapped_skill=tname,
                    obtained_marks=tobt,
                    max_marks=10.0,
                    percentage=round((tobt / 10.0) * 100.0, 2),
                )
            )
        db.flush()

        orchestrator.run_student_pipeline(
            db=db,
            student_id=st.id,
            assessment_result=res,
            company_id=abc.id,
            update_skills_from_topics=True,
        )

    db.commit()
