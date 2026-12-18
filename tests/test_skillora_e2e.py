import io
import os
import re
import sys
import uuid
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.seed import seed_database
from app.database.session import SessionLocal
from main import app


@pytest.fixture(scope="module")
def client():
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


def _login_college(client: TestClient) -> dict:
    res = client.post(
        "/api/auth/login/college",
        json={"email": "placement@skillora.edu", "password": "Placement@2026"},
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _login_student(client: TestClient, email: str) -> dict:
    res = client.post(
        "/api/auth/login/student",
        json={"email": email, "password": "Student@2026"},
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_role_based_access_and_student_isolation(client: TestClient):
    college_hdr = _login_college(client)
    arjun_hdr = _login_student(client, "arjun.demo@gmail.com")
    priya_hdr = _login_student(client, "priya.demo@gmail.com")

    # Student cannot access college routes
    assert client.get("/api/college/dashboard", headers=arjun_hdr).status_code == 403
    assert client.get("/api/college/students", headers=arjun_hdr).status_code == 403

    # Placement team cannot access student-only routes
    assert client.get("/api/student/dashboard", headers=college_hdr).status_code == 403

    # Arjun sees only Arjun; Priya sees only Priya
    arjun_data = client.get("/api/student/dashboard", headers=arjun_hdr).json()
    priya_data = client.get("/api/student/dashboard", headers=priya_hdr).json()
    assert arjun_data["student"]["register_number"] == "21CS001"
    assert priya_data["student"]["register_number"] == "21CS002"
    assert arjun_data["student"]["email"] != priya_data["student"]["email"]


def test_email_validation_rules(client: TestClient):
    hdr = _login_college(client)

    # Reject yahoo, outlook, random domains, and non-ac.in domains
    for bad_email in [
        "student@yahoo.com",
        "student@outlook.com",
        "student@randomdomain.org",
        "student@skillora.edu",
        "not-an-email",
    ]:
        res = client.post(
            "/api/auth/login/student",
            json={"email": bad_email, "password": "Student@2026"},
        )
        assert res.status_code == 422
        assert "Please enter a valid Gmail or college email address ending in .ac.in." in res.text

        create_res = client.post(
            "/api/college/students",
            headers=hdr,
            json={
                "register_number": "21CS888",
                "full_name": "Invalid Email Test",
                "department": "CSE",
                "year_of_study": 4,
                "email": bad_email,
                "password": "Student@2026",
            },
        )
        assert create_res.status_code == 422
        assert "Please enter a valid Gmail or college email address ending in .ac.in." in create_res.text

    # Accept institutional .ac.in subdomain during student creation
    sub_res = client.post(
        "/api/college/students",
        headers=hdr,
        json={
            "register_number": "21CS098",
            "full_name": "Mythili Subdomain",
            "department": "Computer Science",
            "year_of_study": 4,
            "email": "mythili@cse.ksrce.ac.in",
            "password": "Student@2026",
            "cgpa": 8.5,
        },
    )
    assert sub_res.status_code in (201, 400)  # 400 only if already created in an earlier run


def test_student_crud_and_company_skill_gap(client: TestClient):
    hdr = _login_college(client)

    # Create a new student
    res = client.post(
        "/api/college/students",
        headers=hdr,
        json={
            "register_number": "21CS099",
            "full_name": "Deepak Verma",
            "department": "Computer Science",
            "year_of_study": 4,
            "email": "deepak99@gmail.com",
            "password": "Student@2026",
            "cgpa": 7.9,
            "technical_skills": ["Arrays", "SQL"],
            "programming_languages": ["Java"],
            "aptitude_score": 70,
            "communication_score": 68,
        },
    )
    if res.status_code == 400 and "already" in res.text:
        pass
    else:
        assert res.status_code == 201, res.text
        sid = res.json()["id"]
        # Update profile
        upd = client.put(f"/api/college/students/{sid}", headers=hdr, json={"cgpa": 8.1})
        assert upd.status_code == 200
        assert upd.json()["cgpa"] == 8.1

    # Skill Gap Calculation G(i) = R(i) - S(i)
    companies = client.get("/api/college/companies", headers=hdr).json()
    students = client.get("/api/college/students", headers=hdr, params={"search": "21CS001"}).json()
    gap_res = client.get(
        "/api/college/skill-gap",
        headers=hdr,
        params={"student_id": students[0]["id"], "company_id": companies[0]["id"]},
    )
    assert gap_res.status_code == 200
    sg = gap_res.json()["skill_gap"]
    assert 0.0 <= sg["cosine_similarity"] <= 1.0
    for g in sg["gaps"]:
        assert round(g["required_level"] - g["current_level"], 2) == g["gap"]


def test_csv_excel_upload_history_and_two_line_feedback(client: TestClient):
    hdr = _login_college(client)
    arjun_hdr = _login_student(client, "arjun.demo@gmail.com")

    before_count = len(client.get("/api/student/assessments", headers=arjun_hdr).json()["assessments"])

    # 1. Invalid file rejection
    bad = client.post(
        "/api/reports/preview",
        headers=hdr,
        files={"file": ("bad.txt", b"hello", "text/plain")},
        data={"assessment_name": "Bad", "assessment_date": "2026-12-18", "max_marks": "40"},
    )
    assert bad.status_code == 400

    # 2. Excel upload with 1 valid row and 1 invalid (unknown student) row
    df = pd.DataFrame(
        [
            {
                "register_number": "21CS001",
                "student_name": "Arjun Nair",
                "obtained_marks": 34,
                "max_marks": 40,
                "Arrays (10)": 9,
                "Strings (10)": 7,
                "Java (10)": 9,
                "Problem Solving (10)": 9,
            },
            {
                "register_number": "UNKNOWN99",
                "student_name": "Ghost",
                "obtained_marks": 20,
                "max_marks": 40,
                "Arrays (10)": 5,
                "Strings (10)": 5,
                "Java (10)": 5,
                "Problem Solving (10)": 5,
            },
        ]
    )
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)

    unique_assessment = f"Day 2 Test - DSA ({uuid.uuid4().hex[:6]})"
    prev = client.post(
        "/api/reports/preview",
        headers=hdr,
        files={
            "file": (
                "day2_test.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={
            "assessment_name": unique_assessment,
            "assessment_date": "2026-12-17",
            "max_marks": "40",
            "topics_covered": "Arrays, Strings, Java, Problem Solving",
        },
    )
    assert prev.status_code == 200, prev.text
    pdata = prev.json()
    assert pdata["valid_rows"] == 1
    assert pdata["invalid_rows"] == 1

    # Confirm only valid row
    confirm = client.post(
        "/api/reports/confirm",
        headers=hdr,
        json={
            "preview_token": pdata["preview_token"],
            "assessment_name": unique_assessment,
            "assessment_date": "2026-12-17",
            "topics_covered": ["Arrays", "Strings", "Java", "Problem Solving"],
            "max_marks": 40,
            "required_technical_skills": [
                {"skill_name": "Strings", "category": "technical", "required_level": 80}
            ],
            "required_programming_languages": [
                {"skill_name": "Java", "category": "programming", "required_level": 85}
            ],
            "rows": [
                {
                    "row_index": r["row_index"],
                    "register_number": r["register_number"],
                    "student_name": r["student_name"],
                    "obtained_marks": r["obtained_marks"],
                    "max_marks": r["max_marks"],
                    "topic_marks": r["topic_marks"],
                    "include": r["include"],
                }
                for r in pdata["rows"]
            ],
        },
    )
    assert confirm.status_code == 200, confirm.text
    cdata = confirm.json()
    assert cdata["processed_count"] == 1

    fb1 = cdata["processed_results"][0]["feedback_line_1"]
    fb2 = cdata["processed_results"][0]["feedback_line_2"]
    assert fb1 and fb2
    assert not re.search(r"\b(low|medium|high)\s+readiness\b", fb1 + " " + fb2, re.I)

    # Verify history was appended, not overwritten
    after_assessments = client.get("/api/student/assessments", headers=arjun_hdr).json()["assessments"]
    assert len(after_assessments) == before_count + 1


def test_research_evaluation_endpoint(client: TestClient):
    hdr = _login_college(client)
    res = client.get("/api/research/evaluation", headers=hdr)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "trained"
    assert len(data["models"]) == 5
