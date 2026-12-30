"""End-to-end automated test suite for AI-Powered Resume Screening and Job Recommendation System."""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from config import Config
from database.db import session_scope
from database.models import (
    AnalysisHistory,
    Certification,
    EducationDetail,
    ExtractedSkill,
    JobMatch,
    JobRole,
    Resume,
    SkillGap,
    WorkExperience,
)
from models.job_matching import JobRoleClassifier
from modules.resume_analyzer import analyze_resume
from modules.resume_parser import parse_resume, validate_pdf_file
from modules.skill_extractor import extract_skills

SAMPLES_DIR = PROJECT_ROOT / "samples"


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "CSRF token not found in form HTML"
    return match.group(1)


@pytest.fixture()
def app_and_client(tmp_path: Path):
    db_file = tmp_path / "test_screening.db"
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()

    class LocalTestConfig(Config):
        TESTING = True
        SECRET_KEY = "pytest-secret-key"
        DB_ENGINE = "sqlite"
        SQLITE_PATH = str(db_file)
        ALLOW_SQLITE_FALLBACK = True
        UPLOAD_FOLDER = str(uploads_dir)
        CLASSIFIER_PATH = str(tmp_path / "role_clf.joblib")

    app = create_app(LocalTestConfig)
    with app.test_client() as client:
        yield app, client


# ----------------------------------------------------------------------
# 1. Unit Tests: Skill Extractor, PDF Validation, NLP & ML
# ----------------------------------------------------------------------
def test_skill_extractor_guards_short_false_positives():
    prose = (
        "Experienced leader who likes to go to conferences, work in R&D teams, "
        "and build products with rust-free dedication. Grade C student previously, "
        "now focused on React, HTML5, CSS3, and Postgres."
    )
    found = {s["skill_name"] for s in extract_skills(prose)}
    assert "React" in found
    assert "HTML" in found
    assert "CSS" in found
    assert "PostgreSQL" in found
    # Ensure short ambiguous languages did NOT trigger falsely
    assert "Go" not in found
    assert "R" not in found
    assert "Rust" not in found
    assert "C" not in found


def test_skill_extractor_detects_real_short_languages():
    tech = "Programming Languages: C, C++, Go, R, Python, SQL, JavaScript."
    found = {s["skill_name"] for s in extract_skills(tech)}
    assert {"C", "C++", "Go", "R", "Python", "SQL", "JavaScript"}.issubset(found)


def test_pdf_validation_rejects_bad_files():
    ok, msg = validate_pdf_file("resume.txt", b"hello", 5, 5_000_000)
    assert not ok and "PDF" in msg

    ok, msg = validate_pdf_file("fake.pdf", b"NOTAPDF", 100, 5_000_000)
    assert not ok and "valid PDF" in msg

    ok, msg = validate_pdf_file("empty.pdf", b"%PDF-1.4", 0, 5_000_000)
    assert not ok and "empty" in msg

    ok, msg = validate_pdf_file("huge.pdf", b"%PDF-1.4", 6_000_000, 5_000_000)
    assert not ok and "limit" in msg

    ok, _ = validate_pdf_file("good.pdf", b"%PDF-1.7", 1024, 5_000_000)
    assert ok


@pytest.mark.parametrize(
    "filename,expected_name,expected_skills,expected_top_roles",
    [
        (
            "sample_resume_python_ml.pdf",
            "Aarav Mehta",
            {"Python", "Flask", "Scikit-learn", "TensorFlow", "NLP", "Docker", "MySQL"},
            {"Machine Learning Engineer", "Python Developer", "AI Engineer"},
        ),
        (
            "sample_resume_data_analyst.pdf",
            "Maya Kapoor",
            {"SQL", "Excel", "Power BI", "Tableau", "Python", "Pandas", "Statistics"},
            {"Data Analyst", "SQL Developer", "Data Scientist"},
        ),
        (
            "sample_resume_frontend.pdf",
            "Daniel Brooks",
            {"HTML", "CSS", "JavaScript", "TypeScript", "React", "Tailwind CSS", "Jest"},
            {"Frontend Developer", "Web Developer", "Full Stack Developer"},
        ),
    ],
)
def test_parse_and_analyze_sample_pdfs(filename, expected_name, expected_skills, expected_top_roles, tmp_path):
    pdf_path = SAMPLES_DIR / filename
    assert pdf_path.is_file(), f"Missing sample PDF: {pdf_path}"

    parsed = parse_resume(pdf_path)
    assert parsed["candidate_name"] == expected_name
    assert parsed["candidate_email"] and "@example.com" in parsed["candidate_email"]
    assert parsed["candidate_phone"]
    assert len(parsed["education"]) >= 1
    assert len(parsed["experiences"]) >= 1
    assert len(parsed["projects"]) >= 1
    assert len(parsed["certifications"]) >= 1

    analysis = analyze_resume(parsed)
    extracted = {s["skill_name"] for s in analysis["skills"]}
    assert expected_skills.issubset(extracted), f"Missing {expected_skills - extracted} from {extracted}"
    assert analysis["resume_score"] >= 65.0
    assert len(analysis["keywords"]) >= 10
    assert analysis["meta"]["raw_token_count"] > analysis["meta"]["filtered_token_count"]

    clf = JobRoleClassifier(tmp_path / "clf.joblib")
    pred = clf.predict(analysis["cleaned_text"], list(extracted), top_k=3)
    assert pred["predicted_role"] in expected_top_roles, f"Got {pred['top_predictions']}"
    assert pred["cv_accuracy"] >= 80.0


# ----------------------------------------------------------------------
# 2. Full End-to-End Flask + DB + API Integration Tests
# ----------------------------------------------------------------------
def test_full_end_to_end_workflow(app_and_client):
    app, client = app_and_client

    # Public pages & API health
    res = client.get("/")
    assert res.status_code == 200
    assert b"AI-Powered Resume Screening" in res.data or b"ResumeAI" in res.data

    health = client.get("/api/health").get_json()
    assert health["status"] == "ok"
    assert health["active_job_roles"] == 12
    assert health["classifier_cv_accuracy"] >= 80.0

    jobs_resp = client.get("/api/jobs").get_json()
    assert jobs_resp["count"] == 12

    # Unauthenticated access redirects to login / returns 401 on API
    assert client.get("/dashboard").status_code == 302
    assert client.get("/api/dashboard/charts").status_code == 401

    # Register candidate
    reg_page = client.get("/register").get_data(as_text=True)
    csrf = _extract_csrf(reg_page)
    res = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "full_name": "Aarav Mehta",
            "email": "aarav.test@example.com",
            "headline": "Python & ML Engineer",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Account created successfully" in res.data

    # Reject non-PDF upload gracefully
    csrf = _extract_csrf(res.get_data(as_text=True))
    bad_upload = client.post(
        "/upload",
        data={
            "csrf_token": csrf,
            "resume_file": (io.BytesIO(b"not a pdf"), "malware.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert bad_upload.status_code == 200
    assert b"Only PDF" in bad_upload.data

    # Upload real Python & ML sample PDF
    pdf_bytes = (SAMPLES_DIR / "sample_resume_python_ml.pdf").read_bytes()
    upload_resp = client.post(
        "/upload",
        data={
            "csrf_token": csrf,
            "resume_file": (io.BytesIO(pdf_bytes), "sample_resume_python_ml.pdf"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert upload_resp.status_code == 200
    html = upload_resp.get_data(as_text=True)
    assert "Aarav Mehta" in html
    assert "Resume Quality Score" in html
    assert "ML Job Role Classification" in html
    assert "Python" in html and "Scikit-learn" in html

    # Verify all 12 database tables got populated appropriately
    with session_scope() as session:
        resume = session.query(Resume).first()
        assert resume is not None
        resume_id = resume.id
        assert session.query(ExtractedSkill).filter_by(resume_id=resume_id).count() >= 15
        assert session.query(EducationDetail).filter_by(resume_id=resume_id).count() >= 1
        assert session.query(WorkExperience).filter_by(resume_id=resume_id).count() >= 1
        assert session.query(Certification).filter_by(resume_id=resume_id).count() >= 1
        assert session.query(JobMatch).filter_by(resume_id=resume_id).count() == 12
        assert session.query(SkillGap).filter_by(resume_id=resume_id).count() >= 1
        assert session.query(AnalysisHistory).filter_by(resume_id=resume_id).count() >= 1

        top_match = session.query(JobMatch).filter_by(resume_id=resume_id, rank_order=1).one()
        top_role = session.get(JobRole, top_match.job_role_id)
        assert top_role is not None
        assert top_role.role_name in {"Machine Learning Engineer", "Python Developer", "AI Engineer"}
        assert top_match.overall_score >= 65.0

        # Ensure Frontend Developer ranks substantially lower than top ML/Python role
        frontend_role = session.query(JobRole).filter_by(role_name="Frontend Developer").one()
        frontend_match = session.query(JobMatch).filter_by(resume_id=resume_id, job_role_id=frontend_role.id).one()
        assert top_match.overall_score > frontend_match.overall_score + 20.0
        frontend_role_id = frontend_role.id
        top_role_id = top_role.id

    # Dashboard & Chart JSON API
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"jobMatchingChart" in dash.data
    assert b"skillDistributionChart" in dash.data
    assert b"existingVsMissingChart" in dash.data

    charts = client.get(f"/api/dashboard/charts?resume_id={resume_id}").get_json()
    assert charts["has_data"] is True
    assert len(charts["skill_distribution"]["labels"]) >= 3
    assert len(charts["job_matches"]["scores"]) >= 5
    assert charts["job_matches"]["scores"][0] >= charts["job_matches"]["scores"][-1]

    # Recommendations + filtering + recompute
    recs = client.get(f"/recommendations/{resume_id}")
    assert recs.status_code == 200
    recs_filtered = client.get(f"/recommendations/{resume_id}?q=Python&min_score=40")
    assert recs_filtered.status_code == 200
    assert b"Python Developer" in recs_filtered.data

    recomp_csrf = _extract_csrf(recs.get_data(as_text=True))
    recomp = client.post(
        f"/recommendations/{resume_id}/recompute",
        data={"csrf_token": recomp_csrf},
        follow_redirects=True,
    )
    assert recomp.status_code == 200
    assert b"recomputed dynamically" in recomp.data

    # Job details page
    detail = client.get(f"/job/{top_role_id}?resume_id={resume_id}")
    assert detail.status_code == 200
    assert b"Compatibility Breakdown" in detail.data
    assert b"Eligibility Criteria" in detail.data

    # Skill Gap Analysis page & API (compare against Frontend Developer -> should show missing React/TypeScript/CSS)
    gap_page = client.get(f"/skill-gap/{resume_id}/{frontend_role_id}")
    assert gap_page.status_code == 200
    assert b"Missing Technical Skills" in gap_page.data
    gap_json = client.get(f"/api/skill-gap/{resume_id}/{frontend_role_id}").get_json()
    missing_names = {m["skill"] for m in gap_json["missing_skills"]}
    assert "React" in missing_names and "TypeScript" in missing_names

    # Analysis JSON export & API
    export_resp = client.get(f"/analysis/{resume_id}/export")
    assert export_resp.status_code == 200
    exported = json.loads(export_resp.data)
    assert exported["id"] == resume_id
    assert len(exported["skills"]) >= 15

    # Profile update & password change
    prof_page = client.get("/profile").get_data(as_text=True)
    prof_csrf = _extract_csrf(prof_page)
    prof_upd = client.post(
        "/profile",
        data={
            "csrf_token": prof_csrf,
            "action": "profile",
            "full_name": "Aarav M. Mehta",
            "phone": "+91 98765 43210",
            "location": "Bengaluru",
            "headline": "Senior Python & AI Engineer",
            "education_level": "B.Tech CS",
            "experience_years": "3.5",
            "summary": "Building production ML and NLP APIs.",
            "linkedin_url": "linkedin.com/in/aaravmehta",
            "github_url": "github.com/aaravmehta",
            "portfolio_url": "",
        },
        follow_redirects=True,
    )
    assert prof_upd.status_code == 200
    assert b"Profile updated successfully" in prof_upd.data

    # Logout and verify another user cannot access Aarav's resume
    logout_csrf = _extract_csrf(prof_upd.get_data(as_text=True))
    client.post("/logout", data={"csrf_token": logout_csrf}, follow_redirects=True)
    assert client.get(f"/analysis/{resume_id}").status_code == 302

    # Register second user
    reg2 = client.get("/register").get_data(as_text=True)
    client.post(
        "/register",
        data={
            "csrf_token": _extract_csrf(reg2),
            "full_name": "Second User",
            "email": "second@example.com",
            "password": "AnotherPassword123!",
            "confirm_password": "AnotherPassword123!",
        },
        follow_redirects=True,
    )
    # Cross-tenant access must return 404 (not leaked)
    assert client.get(f"/api/resumes/{resume_id}/analysis").status_code == 404
    assert client.get(f"/api/resumes/{resume_id}/matches").status_code == 404
    assert client.get(f"/api/skill-gap/{resume_id}/{top_role_id}").status_code == 404

    # Logout second user, log back in as Aarav, delete resume
    out2 = _extract_csrf(client.get("/profile").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": out2}, follow_redirects=True)
    login_page = client.get("/login").get_data(as_text=True)
    logged_in = client.post(
        "/login",
        data={
            "csrf_token": _extract_csrf(login_page),
            "email": "aarav.test@example.com",
            "password": "StrongPassword123!",
        },
        follow_redirects=True,
    )
    assert b"Welcome back" in logged_in.data

    del_csrf = _extract_csrf(client.get("/upload").get_data(as_text=True))
    deleted = client.post(
        f"/resume/{resume_id}/delete",
        data={"csrf_token": del_csrf},
        follow_redirects=True,
    )
    assert deleted.status_code == 200
    assert b"Deleted resume" in deleted.data
    with session_scope() as session:
        assert session.query(Resume).count() == 0
        assert session.query(ExtractedSkill).count() == 0
        assert session.query(JobMatch).count() == 0
