"""Main Flask application for AI-Powered Resume Screening and Job Recommendation System."""

from __future__ import annotations

import hmac
import json
import logging
import os
import re
import secrets
import uuid
from functools import wraps
from pathlib import Path
from typing import Callable

from flask import (
    Flask,
    Response,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from sqlalchemy import desc, func, select
from sqlalchemy.orm import joinedload
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from database.db import get_active_backend, init_engine, remove_session, session_scope
from database.models import (
    AnalysisHistory,
    CandidateProfile,
    Certification,
    EducationDetail,
    ExtractedSkill,
    JobMatch,
    JobRole,
    Resume,
    User,
    WorkExperience,
)
from models.job_matching import JobRoleClassifier
from modules.job_recommender import compute_and_store_job_matches, load_active_jobs, serialize_match_view
from modules.resume_analyzer import analyze_resume
from modules.resume_parser import parse_resume, validate_pdf_file
from modules.skill_extractor import summarize_skills
from modules.skill_gap_analyzer import analyze_and_store_skill_gap

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
SAFE_URL_RE = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)


def _generate_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["_csrf_token"] = token
    return token


def _validate_csrf() -> bool:
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return True
    session_token = session.get("_csrf_token", "")
    submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    if not session_token or not submitted:
        return False
    return hmac.compare_digest(session_token, submitted)


def _sanitize_url(raw: str | None) -> str | None:
    val = (raw or "").strip()
    if not val:
        return None
    if not val.lower().startswith(("http://", "https://")):
        val = "https://" + val
    return val[:255] if SAFE_URL_RE.match(val) else None


def _get_user_resumes(db_session, user_id: int) -> list[Resume]:
    return list(
        db_session.scalars(
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(desc(Resume.uploaded_at), desc(Resume.id))
        ).all()
    )


def _get_owned_resume(db_session, user_id: int, resume_id: int | None = None, *, with_relations: bool = False) -> Resume | None:
    stmt = select(Resume).where(Resume.user_id == user_id)
    if with_relations:
        stmt = stmt.options(
            joinedload(Resume.skills),
            joinedload(Resume.education),
            joinedload(Resume.experiences),
            joinedload(Resume.certifications),
            joinedload(Resume.matches).joinedload(JobMatch.job_role).joinedload(JobRole.description_record),
        )
    if resume_id is not None:
        stmt = stmt.where(Resume.id == resume_id)
        return db_session.scalars(stmt).unique().first()
    stmt = stmt.order_by(desc(Resume.uploaded_at), desc(Resume.id))
    return db_session.scalars(stmt).unique().first()


def _list_available_samples(samples_dir: str) -> list[dict]:
    folder = Path(samples_dir)
    if not folder.is_dir():
        return []
    labels = {
        "sample_resume_python_ml.pdf": ("Python & ML Engineer Sample", "Python, Flask, Scikit-learn, TensorFlow, NLP, Docker, SQL"),
        "sample_resume_data_analyst.pdf": ("Data Analyst Sample", "SQL, Excel, Power BI, Python, Pandas, Statistics, Tableau"),
        "sample_resume_frontend.pdf": ("Frontend Developer Sample", "React, TypeScript, JavaScript, HTML5, CSS3, Tailwind, Jest"),
    }
    items: list[dict] = []
    for path in sorted(folder.glob("*.pdf")):
        title, tags = labels.get(path.name, (path.stem.replace("_", " ").title(), "Sample PDF Resume"))
        items.append(
            {
                "filename": path.name,
                "title": title,
                "tags": tags,
                "size_kb": round(path.stat().st_size / 1024, 1),
            }
        )
    return items


def create_app(config_cls: type[Config] = Config) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config.from_object(config_cls)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["MODEL_DIR"]).mkdir(parents=True, exist_ok=True)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    init_engine(config_cls)
    classifier = JobRoleClassifier(app.config["CLASSIFIER_PATH"])
    app.extensions["role_classifier"] = classifier

    @app.teardown_appcontext
    def _cleanup_session(_exc=None) -> None:
        remove_session()

    @app.before_request
    def _load_user_and_check_csrf():
        g.user = None
        user_id = session.get("user_id")
        if user_id is not None:
            with session_scope() as db_session:
                user = db_session.get(User, user_id)
                if user is not None:
                    db_session.expunge(user)
                    g.user = user
                else:
                    session.clear()

        if app.config.get("WTF_CSRF_ENABLED", True) and not _validate_csrf():
            if request.path.startswith("/api/"):
                return jsonify({"error": "Invalid or missing CSRF token."}), 400
            flash("Your session expired or the form token was invalid. Please try again.", "danger")
            return redirect(request.referrer or url_for("index"))

    @app.context_processor
    def _inject_globals() -> dict:
        sidebar_resumes: list[dict] = []
        if g.get("user") is not None:
            with session_scope() as db_session:
                rows = _get_user_resumes(db_session, g.user.id)
                sidebar_resumes = [
                    {
                        "id": r.id,
                        "original_filename": r.original_filename,
                        "resume_score": round(r.resume_score, 1),
                        "predicted_role": r.predicted_role or "Analyzed",
                    }
                    for r in rows
                ]
        return {
            "csrf_token": _generate_csrf_token,
            "current_user": g.get("user"),
            "db_backend": get_active_backend(),
            "app_name": app.config["APP_NAME"],
            "sidebar_resumes": sidebar_resumes,
            "classifier_accuracy": classifier.cv_accuracy,
        }

    def login_required(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please sign in to access your candidate workspace.", "warning")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)

        return wrapped

    # ------------------------------------------------------------------
    # Error Handlers
    # ------------------------------------------------------------------
    @app.errorhandler(400)
    def handle_400(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Bad request."}), 400
        return render_template("error.html", code=400, title="Bad Request", message="The request could not be processed. Please check your input and try again."), 400

    @app.errorhandler(403)
    def handle_403(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Access denied."}), 403
        return render_template("error.html", code=403, title="Access Denied", message="You do not have permission to view this resource."), 403

    @app.errorhandler(404)
    def handle_404(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return render_template("error.html", code=404, title="Page Not Found", message="The page or record you requested could not be found."), 404

    @app.errorhandler(413)
    def handle_413(_err):
        max_mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        flash(f"File too large. Maximum allowed PDF upload size is {max_mb} MB.", "danger")
        return redirect(url_for("upload_resume"))

    @app.errorhandler(500)
    def handle_500(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred while processing your request."), 500

    # ------------------------------------------------------------------
    # Public & Auth Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        with session_scope() as db_session:
            jobs = load_active_jobs(db_session)
            total_users = db_session.scalar(select(func.count(User.id))) or 0
            total_resumes = db_session.scalar(select(func.count(Resume.id))) or 0
        categories = sorted({j["category"] for j in jobs})
        return render_template(
            "index.html",
            jobs=jobs[:6],
            total_jobs=len(jobs),
            total_categories=len(categories),
            total_users=total_users,
            total_resumes=total_resumes,
            samples=_list_available_samples(app.config["SAMPLES_FOLDER"]),
        )

    @app.route("/samples/<path:filename>")
    def download_sample(filename: str):
        safe = secure_filename(filename)
        if not safe.lower().endswith(".pdf"):
            abort(404)
        folder = Path(app.config["SAMPLES_FOLDER"]).resolve()
        target = (folder / safe).resolve()
        if not target.is_file() or target.parent != folder:
            abort(404)
        return send_from_directory(folder, safe, as_attachment=True)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user is not None:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm_password = request.form.get("confirm_password") or ""
            headline = (request.form.get("headline") or "").strip()[:200] or None

            errors: list[str] = []
            if len(full_name) < 2:
                errors.append("Please enter your full name (at least 2 characters).")
            if not EMAIL_RE.match(email):
                errors.append("Please enter a valid email address.")
            if len(password) < 8:
                errors.append("Password must be at least 8 characters long.")
            if password != confirm_password:
                errors.append("Password and confirm password do not match.")

            if not errors:
                with session_scope() as db_session:
                    existing = db_session.scalar(select(User).where(User.email == email))
                    if existing is not None:
                        errors.append("An account with this email address already exists.")
                    else:
                        user = User(
                            full_name=full_name,
                            email=email,
                            password_hash=generate_password_hash(password),
                            role="candidate",
                        )
                        db_session.add(user)
                        db_session.flush()
                        profile = CandidateProfile(user_id=user.id, headline=headline)
                        db_session.add(profile)
                        db_session.flush()
                        session.clear()
                        session["user_id"] = user.id
                        session.permanent = True
                        flash("Account created successfully! Upload your PDF resume to start screening.", "success")
                        return redirect(url_for("upload_resume"))

            for err in errors:
                flash(err, "danger")
            return render_template("register.html", form_data={"full_name": full_name, "email": email, "headline": headline or ""})

        return render_template("register.html", form_data={})

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user is not None:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            next_url = request.args.get("next") or request.form.get("next") or ""

            if not email or not password:
                flash("Please enter both your email address and password.", "danger")
                return render_template("login.html", email=email)

            with session_scope() as db_session:
                user = db_session.scalar(select(User).where(User.email == email))
                if user is None or not check_password_hash(user.password_hash, password):
                    flash("Invalid email address or password.", "danger")
                    return render_template("login.html", email=email)

                session.clear()
                session["user_id"] = user.id
                session.permanent = True
                flash(f"Welcome back, {user.full_name}!", "success")

                # Prevent open redirects
                if next_url.startswith("/") and not next_url.startswith("//"):
                    return redirect(next_url)
                return redirect(url_for("dashboard"))

        return render_template("login.html", email="")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        flash("You have been logged out securely.", "info")
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # Candidate Dashboard
    # ------------------------------------------------------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        requested_id = request.args.get("resume_id", type=int)
        with session_scope() as db_session:
            all_resumes = _get_user_resumes(db_session, g.user.id)
            active_resume = _get_owned_resume(db_session, g.user.id, requested_id, with_relations=True)

            history_rows = list(
                db_session.scalars(
                    select(AnalysisHistory)
                    .where(AnalysisHistory.user_id == g.user.id)
                    .order_by(desc(AnalysisHistory.created_at), desc(AnalysisHistory.id))
                    .limit(8)
                ).all()
            )
            history = [
                {
                    "id": h.id,
                    "resume_id": h.resume_id,
                    "action_type": h.action_type,
                    "summary": h.summary,
                    "top_job_role": h.top_job_role,
                    "top_match_score": round(h.top_match_score, 1),
                    "skills_count": h.skills_count,
                    "resume_score": round(h.resume_score, 1),
                    "created_at": h.created_at,
                }
                for h in history_rows
            ]

            context = {
                "total_resumes": len(all_resumes),
                "active_resume": None,
                "skills": [],
                "skill_summary": {"total_skills": 0, "programming_language_count": 0, "category_counts": {}},
                "top_matches": [],
                "top_match": None,
                "gap_preview": None,
                "history": history,
                "samples": _list_available_samples(app.config["SAMPLES_FOLDER"]),
            }

            if active_resume is not None:
                skills_list = [
                    {
                        "skill_name": s.skill_name,
                        "category": s.category,
                        "is_programming_language": s.is_programming_language,
                        "frequency": s.frequency,
                        "proficiency_level": s.proficiency_level,
                    }
                    for s in sorted(active_resume.skills, key=lambda x: (-x.frequency, x.skill_name))
                ]
                matches = sorted(active_resume.matches, key=lambda m: m.rank_order)
                serialized_matches = [serialize_match_view(m) for m in matches[:5]]
                top_match = serialized_matches[0] if serialized_matches else None

                gap_preview = None
                if matches:
                    top_role = matches[0].job_role
                    gap_preview = analyze_and_store_skill_gap(db_session, active_resume, top_role)

                context.update(
                    {
                        "active_resume": {
                            "id": active_resume.id,
                            "original_filename": active_resume.original_filename,
                            "candidate_name": active_resume.candidate_name or g.user.full_name,
                            "predicted_role": active_resume.predicted_role,
                            "role_confidence": round(active_resume.role_confidence, 1),
                            "resume_score": round(active_resume.resume_score, 1),
                            "total_words": active_resume.total_words,
                            "page_count": active_resume.page_count,
                            "uploaded_at": active_resume.uploaded_at,
                            "education_count": len(active_resume.education),
                            "experience_count": len(active_resume.experiences),
                            "cert_count": len(active_resume.certifications),
                        },
                        "skills": skills_list[:16],
                        "skill_summary": summarize_skills(skills_list),
                        "top_matches": serialized_matches,
                        "top_match": top_match,
                        "gap_preview": gap_preview,
                    }
                )

        return render_template("dashboard.html", **context)

    # ------------------------------------------------------------------
    # Resume Upload & Processing Pipeline
    # ------------------------------------------------------------------
    @app.route("/upload", methods=["GET", "POST"])
    @login_required
    def upload_resume():
        samples = _list_available_samples(app.config["SAMPLES_FOLDER"])
        if request.method == "POST":
            uploaded = request.files.get("resume_file")
            if uploaded is None or not uploaded.filename:
                flash("Please select a PDF resume file to upload.", "danger")
                return render_template("upload_resume.html", samples=samples, resumes=[])

            original_name = secure_filename(uploaded.filename) or "resume.pdf"
            uploaded.stream.seek(0, os.SEEK_END)
            file_size = uploaded.stream.tell()
            uploaded.stream.seek(0)
            head = uploaded.stream.read(8)
            uploaded.stream.seek(0)

            valid, error_msg = validate_pdf_file(
                original_name,
                head,
                file_size,
                app.config["MAX_CONTENT_LENGTH"],
            )
            if not valid:
                flash(error_msg, "danger")
                return redirect(url_for("upload_resume"))

            stored_name = f"{uuid.uuid4().hex}_{original_name}"
            dest_path = Path(app.config["UPLOAD_FOLDER"]).resolve() / stored_name
            uploaded.save(dest_path)

            try:
                parsed = parse_resume(dest_path)
                analysis = analyze_resume(parsed)
                skill_names = [s["skill_name"] for s in analysis["skills"]]
                prediction = classifier.predict(analysis["cleaned_text"], skill_names, top_k=3)
                analysis["meta"]["top_role_predictions"] = prediction["top_predictions"]
                analysis["meta"]["classifier_cv_accuracy"] = prediction["cv_accuracy"]
            except Exception as exc:
                if dest_path.is_file():
                    dest_path.unlink(missing_ok=True)
                app.logger.exception("Resume parsing failed for %s", original_name)
                flash(f"Failed to analyze PDF resume: {exc}", "danger")
                return redirect(url_for("upload_resume"))

            try:
                with session_scope() as db_session:
                    resume = Resume(
                        user_id=g.user.id,
                        original_filename=original_name,
                        stored_filename=stored_name,
                        file_path=str(dest_path),
                        file_size_bytes=file_size,
                        page_count=parsed["page_count"],
                        raw_text=parsed["raw_text"],
                        cleaned_text=analysis["cleaned_text"],
                        candidate_name=parsed["candidate_name"] or g.user.full_name,
                        candidate_email=parsed["candidate_email"] or g.user.email,
                        candidate_phone=parsed["candidate_phone"],
                        summary_snippet=parsed["summary_snippet"],
                        predicted_role=prediction["predicted_role"],
                        role_confidence=prediction["confidence"],
                        resume_score=analysis["resume_score"],
                        total_words=analysis["total_words"],
                        sections_json=json.dumps(parsed["sections"]),
                        projects_json=json.dumps(parsed["projects"]),
                        keywords_json=json.dumps(analysis["keywords"]),
                        analysis_meta_json=json.dumps(analysis["meta"]),
                    )
                    db_session.add(resume)
                    db_session.flush()

                    for sk in analysis["skills"]:
                        db_session.add(
                            ExtractedSkill(
                                resume_id=resume.id,
                                skill_name=sk["skill_name"],
                                category=sk["category"],
                                is_programming_language=bool(sk["is_programming_language"]),
                                frequency=int(sk["frequency"]),
                                proficiency_level=sk["proficiency_level"],
                                context_snippet=sk["context_snippet"],
                            )
                        )

                    for edu in parsed["education"]:
                        db_session.add(
                            EducationDetail(
                                resume_id=resume.id,
                                degree=edu["degree"],
                                field_of_study=edu["field_of_study"],
                                institution=edu["institution"],
                                graduation_year=edu["graduation_year"],
                                grade_or_gpa=edu["grade_or_gpa"],
                                raw_text=edu["raw_text"],
                            )
                        )

                    for exp in parsed["experiences"]:
                        db_session.add(
                            WorkExperience(
                                resume_id=resume.id,
                                job_title=exp["job_title"],
                                company=exp["company"],
                                duration_text=exp["duration_text"],
                                start_year=exp["start_year"],
                                end_year=exp["end_year"],
                                description=exp["description"],
                            )
                        )

                    for cert in parsed["certifications"]:
                        db_session.add(
                            Certification(
                                resume_id=resume.id,
                                certification_name=cert["certification_name"],
                                issuer=cert["issuer"],
                                issue_year=cert["issue_year"],
                                raw_text=cert["raw_text"],
                            )
                        )

                    # Enrich empty fields on candidate profile automatically
                    profile = db_session.scalar(
                        select(CandidateProfile).where(CandidateProfile.user_id == g.user.id)
                    )
                    if profile is None:
                        profile = CandidateProfile(user_id=g.user.id)
                        db_session.add(profile)
                    if not profile.phone and parsed["candidate_phone"]:
                        profile.phone = parsed["candidate_phone"][:40]
                    if not profile.linkedin_url and parsed["linkedin_url"]:
                        profile.linkedin_url = parsed["linkedin_url"][:255]
                    if not profile.github_url and parsed["github_url"]:
                        profile.github_url = parsed["github_url"][:255]
                    if not profile.education_level and parsed["education"]:
                        profile.education_level = parsed["education"][0]["degree"][:120]
                    if profile.experience_years == 0.0 and parsed["estimated_experience_years"] > 0:
                        profile.experience_years = parsed["estimated_experience_years"]
                    if not profile.summary and parsed["summary_snippet"]:
                        profile.summary = parsed["summary_snippet"]

                    db_session.flush()
                    db_session.refresh(resume)

                    matches = compute_and_store_job_matches(db_session, resume)
                    top_role_name = None
                    top_score = 0.0
                    if matches:
                        best = min(matches, key=lambda m: m.rank_order)
                        top_role = db_session.get(JobRole, best.job_role_id)
                        if top_role is not None:
                            top_role_name = top_role.role_name
                            top_score = best.overall_score
                            analyze_and_store_skill_gap(db_session, resume, top_role)

                    db_session.add(
                        AnalysisHistory(
                            user_id=g.user.id,
                            resume_id=resume.id,
                            action_type="RESUME_ANALYZED",
                            summary=(
                                f"Uploaded and analyzed '{original_name}': extracted "
                                f"{len(analysis['skills'])} skills across {parsed['page_count']} page(s)."
                            )[:300],
                            top_job_role=top_role_name,
                            top_match_score=top_score,
                            skills_count=len(analysis["skills"]),
                            resume_score=analysis["resume_score"],
                        )
                    )
                    resume_id = resume.id

                flash(
                    f"Resume analyzed! Extracted {len(analysis['skills'])} technical skills and ranked "
                    f"compatible jobs.",
                    "success",
                )
                return redirect(url_for("analysis", resume_id=resume_id))
            except Exception:
                if dest_path.is_file():
                    dest_path.unlink(missing_ok=True)
                app.logger.exception("Database error while saving resume analysis")
                flash("Could not save resume analysis to the database. Please try again.", "danger")
                return redirect(url_for("upload_resume"))

        with session_scope() as db_session:
            resumes = [
                {
                    "id": r.id,
                    "original_filename": r.original_filename,
                    "file_size_kb": round(r.file_size_bytes / 1024, 1),
                    "page_count": r.page_count,
                    "resume_score": round(r.resume_score, 1),
                    "predicted_role": r.predicted_role,
                    "uploaded_at": r.uploaded_at,
                }
                for r in _get_user_resumes(db_session, g.user.id)
            ]
        return render_template("upload_resume.html", samples=samples, resumes=resumes)

    @app.route("/resume/<int:resume_id>/delete", methods=["POST"])
    @login_required
    def delete_resume(resume_id: int):
        stored_path: Path | None = None
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id)
            if resume is None:
                abort(404)
            stored_path = Path(resume.file_path)
            name = resume.original_filename
            db_session.delete(resume)

        if stored_path is not None and stored_path.is_file():
            try:
                upload_root = Path(app.config["UPLOAD_FOLDER"]).resolve()
                if stored_path.resolve().parent == upload_root:
                    stored_path.unlink(missing_ok=True)
            except OSError:
                pass

        flash(f"Deleted resume '{name}' and its analysis records.", "info")
        return redirect(url_for("upload_resume"))

    # ------------------------------------------------------------------
    # Resume Analysis
    # ------------------------------------------------------------------
    @app.route("/analysis")
    @app.route("/analysis/<int:resume_id>")
    @login_required
    def analysis(resume_id: int | None = None):
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                flash("Upload a PDF resume first to view detailed NLP analysis.", "info")
                return redirect(url_for("upload_resume"))

            skills_list = [
                {
                    "skill_name": s.skill_name,
                    "category": s.category,
                    "is_programming_language": s.is_programming_language,
                    "frequency": s.frequency,
                    "proficiency_level": s.proficiency_level,
                    "context_snippet": s.context_snippet,
                }
                for s in sorted(resume.skills, key=lambda x: (-x.frequency, x.category, x.skill_name))
            ]
            skill_summary = summarize_skills(skills_list)
            sections = json.loads(resume.sections_json or "{}")
            projects = json.loads(resume.projects_json or "[]")
            keywords = json.loads(resume.keywords_json or "[]")
            meta = json.loads(resume.analysis_meta_json or "{}")

            top_matches = [
                serialize_match_view(m)
                for m in sorted(resume.matches, key=lambda x: x.rank_order)[:4]
            ]

            education = [
                {
                    "degree": e.degree,
                    "field_of_study": e.field_of_study,
                    "institution": e.institution,
                    "graduation_year": e.graduation_year,
                    "grade_or_gpa": e.grade_or_gpa,
                }
                for e in resume.education
            ]
            experiences = [
                {
                    "job_title": x.job_title,
                    "company": x.company,
                    "duration_text": x.duration_text,
                    "description": x.description,
                }
                for x in resume.experiences
            ]
            certifications = [
                {
                    "certification_name": c.certification_name,
                    "issuer": c.issuer,
                    "issue_year": c.issue_year,
                }
                for c in resume.certifications
            ]

            resume_data = {
                "id": resume.id,
                "original_filename": resume.original_filename,
                "file_size_kb": round(resume.file_size_bytes / 1024, 1),
                "page_count": resume.page_count,
                "candidate_name": resume.candidate_name,
                "candidate_email": resume.candidate_email,
                "candidate_phone": resume.candidate_phone,
                "summary_snippet": resume.summary_snippet,
                "predicted_role": resume.predicted_role,
                "role_confidence": round(resume.role_confidence, 1),
                "resume_score": round(resume.resume_score, 1),
                "total_words": resume.total_words,
                "uploaded_at": resume.uploaded_at,
                "raw_text_preview": resume.raw_text[:2500],
            }

        return render_template(
            "analysis.html",
            resume=resume_data,
            skills=skills_list,
            skill_summary=skill_summary,
            sections=sections,
            projects=projects,
            keywords=keywords,
            meta=meta,
            education=education,
            experiences=experiences,
            certifications=certifications,
            top_matches=top_matches,
        )

    @app.route("/analysis/<int:resume_id>/export")
    @login_required
    def export_analysis(resume_id: int):
        payload = _build_analysis_payload(g.user.id, resume_id)
        if payload is None:
            abort(404)
        return Response(
            json.dumps(payload, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="resume_analysis_{resume_id}.json"'},
        )

    # ------------------------------------------------------------------
    # Job Recommendations & Job Details
    # ------------------------------------------------------------------
    @app.route("/recommendations")
    @app.route("/recommendations/<int:resume_id>")
    @login_required
    def recommendations(resume_id: int | None = None):
        category_filter = (request.args.get("category") or "").strip()
        min_score = request.args.get("min_score", default=0, type=int) or 0
        query = (request.args.get("q") or "").strip().lower()

        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                flash("Upload a resume first to generate personalized job recommendations.", "info")
                return redirect(url_for("upload_resume"))

            if not resume.matches:
                compute_and_store_job_matches(db_session, resume)
                db_session.refresh(resume)

            all_matches = [
                serialize_match_view(m)
                for m in sorted(resume.matches, key=lambda x: x.rank_order)
            ]
            categories = sorted({m["category"] for m in all_matches})

            filtered = []
            for m in all_matches:
                if category_filter and m["category"] != category_filter:
                    continue
                if m["overall_score"] < min_score:
                    continue
                if query and query not in m["role_name"].lower() and query not in m["description"].lower() and not any(query in sk.lower() for sk in m["required_skills"]):
                    continue
                filtered.append(m)

            resume_info = {
                "id": resume.id,
                "original_filename": resume.original_filename,
                "predicted_role": resume.predicted_role,
                "role_confidence": round(resume.role_confidence, 1),
                "skills_count": len(resume.skills),
            }

        return render_template(
            "recommendations.html",
            resume=resume_info,
            matches=filtered,
            total_matches=len(all_matches),
            categories=categories,
            selected_category=category_filter,
            min_score=min_score,
            query=request.args.get("q", ""),
        )

    @app.route("/recommendations/<int:resume_id>/recompute", methods=["POST"])
    @login_required
    def recompute_recommendations(resume_id: int):
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                abort(404)
            matches = compute_and_store_job_matches(db_session, resume)
            if matches:
                best = min(matches, key=lambda m: m.rank_order)
                role = db_session.get(JobRole, best.job_role_id)
                db_session.add(
                    AnalysisHistory(
                        user_id=g.user.id,
                        resume_id=resume.id,
                        action_type="MATCHES_REFRESHED",
                        summary=f"Refreshed TF-IDF job matching across {len(matches)} active job roles.",
                        top_job_role=role.role_name if role else None,
                        top_match_score=best.overall_score,
                        skills_count=len(resume.skills),
                        resume_score=resume.resume_score,
                    )
                )
        flash("Job compatibility scores were recomputed dynamically.", "success")
        return redirect(url_for("recommendations", resume_id=resume_id))

    @app.route("/job/<int:job_role_id>")
    @login_required
    def job_details(job_role_id: int):
        requested_resume_id = request.args.get("resume_id", type=int)
        with session_scope() as db_session:
            job_role = db_session.scalars(
                select(JobRole)
                .options(joinedload(JobRole.description_record))
                .where(JobRole.id == job_role_id)
            ).first()
            if job_role is None or job_role.description_record is None:
                abort(404)

            jd = job_role.description_record
            job = {
                "id": job_role.id,
                "role_name": job_role.role_name,
                "category": job_role.category,
                "experience_level": job_role.experience_level,
                "salary_range": job_role.salary_range,
                "employment_type": job_role.employment_type,
                "location": job_role.location,
                "description": jd.description,
                "responsibilities": jd.responsibilities or "",
                "required_skills": json.loads(jd.required_skills_json or "[]"),
                "preferred_skills": json.loads(jd.preferred_skills_json or "[]"),
                "min_education": jd.min_education or "",
                "min_experience_years": jd.min_experience_years,
                "eligibility_criteria": jd.eligibility_criteria or "",
            }

            resume = _get_owned_resume(db_session, g.user.id, requested_resume_id, with_relations=True)
            match_view = None
            candidate_skills_lower: set[str] = set()
            resume_id = None
            if resume is not None:
                resume_id = resume.id
                candidate_skills_lower = {s.skill_name.lower() for s in resume.skills}
                match_row = next((m for m in resume.matches if m.job_role_id == job_role.id), None)
                if match_row is None:
                    compute_and_store_job_matches(db_session, resume)
                    db_session.refresh(resume)
                    match_row = next((m for m in resume.matches if m.job_role_id == job_role.id), None)
                if match_row is not None:
                    match_view = serialize_match_view(match_row)

            resp_bullets = [item.strip() for item in job["responsibilities"].split(";") if item.strip()]

        return render_template(
            "job_details.html",
            job=job,
            responsibilities_list=resp_bullets,
            match=match_view,
            resume_id=resume_id,
            candidate_skills_lower=candidate_skills_lower,
        )

    # ------------------------------------------------------------------
    # Skill Gap Analysis
    # ------------------------------------------------------------------
    @app.route("/skill-gap")
    @app.route("/skill-gap/<int:resume_id>")
    @app.route("/skill-gap/<int:resume_id>/<int:job_role_id>")
    @login_required
    def skill_gap(resume_id: int | None = None, job_role_id: int | None = None):
        selected_job_param = job_role_id or request.args.get("job_id", type=int)
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                flash("Upload a resume first to perform skill gap analysis.", "info")
                return redirect(url_for("upload_resume"))

            roles = list(
                db_session.scalars(
                    select(JobRole)
                    .options(joinedload(JobRole.description_record))
                    .where(JobRole.is_active.is_(True))
                    .order_by(JobRole.role_name)
                ).all()
            )
            if not roles:
                abort(404)

            target_role = None
            if selected_job_param is not None:
                target_role = next((r for r in roles if r.id == selected_job_param), None)
            if target_role is None and resume.matches:
                best_match = min(resume.matches, key=lambda m: m.rank_order)
                target_role = next((r for r in roles if r.id == best_match.job_role_id), None)
            if target_role is None:
                target_role = roles[0]

            gap_data = analyze_and_store_skill_gap(db_session, resume, target_role)
            match_map = {m.job_role_id: round(m.overall_score, 1) for m in resume.matches}
            role_options = [
                {
                    "id": r.id,
                    "role_name": r.role_name,
                    "category": r.category,
                    "score": match_map.get(r.id),
                }
                for r in roles
            ]
            role_options.sort(key=lambda item: (-(item["score"] or 0.0), item["role_name"]))

            resume_info = {
                "id": resume.id,
                "original_filename": resume.original_filename,
                "skills_count": len(resume.skills),
            }

        return render_template(
            "skill_gap.html",
            resume=resume_info,
            gap=gap_data,
            role_options=role_options,
            match_score=match_map.get(target_role.id),
        )

    # ------------------------------------------------------------------
    # Profile Management
    # ------------------------------------------------------------------
    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        if request.method == "POST":
            action = request.form.get("action", "profile")
            with session_scope() as db_session:
                user = db_session.get(User, g.user.id)
                if user is None:
                    abort(404)
                prof = db_session.scalar(
                    select(CandidateProfile).where(CandidateProfile.user_id == user.id)
                )
                if prof is None:
                    prof = CandidateProfile(user_id=user.id)
                    db_session.add(prof)

                if action == "password":
                    current_pw = request.form.get("current_password") or ""
                    new_pw = request.form.get("new_password") or ""
                    confirm_pw = request.form.get("confirm_password") or ""
                    if not check_password_hash(user.password_hash, current_pw):
                        flash("Current password is incorrect.", "danger")
                    elif len(new_pw) < 8:
                        flash("New password must be at least 8 characters.", "danger")
                    elif new_pw != confirm_pw:
                        flash("New password and confirmation do not match.", "danger")
                    else:
                        user.password_hash = generate_password_hash(new_pw)
                        flash("Password updated successfully.", "success")
                else:
                    full_name = (request.form.get("full_name") or "").strip()
                    if len(full_name) < 2:
                        flash("Full name must be at least 2 characters.", "danger")
                        return redirect(url_for("profile"))

                    exp_raw = request.form.get("experience_years", "0").strip()
                    try:
                        exp_years = max(0.0, min(50.0, float(exp_raw or 0.0)))
                    except ValueError:
                        exp_years = 0.0

                    user.full_name = full_name[:150]
                    prof.phone = (request.form.get("phone") or "").strip()[:40] or None
                    prof.location = (request.form.get("location") or "").strip()[:150] or None
                    prof.headline = (request.form.get("headline") or "").strip()[:200] or None
                    prof.summary = (request.form.get("summary") or "").strip()[:1500] or None
                    prof.education_level = (request.form.get("education_level") or "").strip()[:120] or None
                    prof.experience_years = exp_years
                    prof.linkedin_url = _sanitize_url(request.form.get("linkedin_url"))
                    prof.github_url = _sanitize_url(request.form.get("github_url"))
                    prof.portfolio_url = _sanitize_url(request.form.get("portfolio_url"))
                    flash("Profile updated successfully.", "success")
            return redirect(url_for("profile"))

        with session_scope() as db_session:
            user = db_session.get(User, g.user.id)
            prof = db_session.scalar(
                select(CandidateProfile).where(CandidateProfile.user_id == g.user.id)
            )
            resume_count = db_session.scalar(
                select(func.count(Resume.id)).where(Resume.user_id == g.user.id)
            ) or 0
            user_data = {
                "full_name": user.full_name if user else "",
                "email": user.email if user else "",
                "created_at": user.created_at if user else None,
            }
            prof_data = {
                "phone": prof.phone if prof else "",
                "location": prof.location if prof else "",
                "headline": prof.headline if prof else "",
                "summary": prof.summary if prof else "",
                "education_level": prof.education_level if prof else "",
                "experience_years": prof.experience_years if prof else 0.0,
                "linkedin_url": prof.linkedin_url if prof else "",
                "github_url": prof.github_url if prof else "",
                "portfolio_url": prof.portfolio_url if prof else "",
            }

        return render_template("profile.html", user_data=user_data, prof=prof_data, resume_count=resume_count)

    # ------------------------------------------------------------------
    # JSON API Endpoints
    # ------------------------------------------------------------------
    def _build_analysis_payload(user_id: int, resume_id: int) -> dict | None:
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, user_id, resume_id, with_relations=True)
            if resume is None:
                return None
            return {
                "id": resume.id,
                "original_filename": resume.original_filename,
                "candidate_name": resume.candidate_name,
                "candidate_email": resume.candidate_email,
                "candidate_phone": resume.candidate_phone,
                "predicted_role": resume.predicted_role,
                "role_confidence": round(resume.role_confidence, 1),
                "resume_score": round(resume.resume_score, 1),
                "total_words": resume.total_words,
                "page_count": resume.page_count,
                "skills": [
                    {
                        "skill_name": s.skill_name,
                        "category": s.category,
                        "is_programming_language": s.is_programming_language,
                        "frequency": s.frequency,
                        "proficiency_level": s.proficiency_level,
                    }
                    for s in resume.skills
                ],
                "education": [
                    {
                        "degree": e.degree,
                        "field_of_study": e.field_of_study,
                        "institution": e.institution,
                        "graduation_year": e.graduation_year,
                        "grade_or_gpa": e.grade_or_gpa,
                    }
                    for e in resume.education
                ],
                "work_experience": [
                    {
                        "job_title": w.job_title,
                        "company": w.company,
                        "duration_text": w.duration_text,
                        "description": w.description,
                    }
                    for w in resume.experiences
                ],
                "certifications": [
                    {
                        "certification_name": c.certification_name,
                        "issuer": c.issuer,
                        "issue_year": c.issue_year,
                    }
                    for c in resume.certifications
                ],
                "projects": json.loads(resume.projects_json or "[]"),
                "keywords": json.loads(resume.keywords_json or "[]"),
                "analysis_meta": json.loads(resume.analysis_meta_json or "{}"),
            }

    @app.route("/api/health")
    def api_health():
        with session_scope() as db_session:
            job_count = db_session.scalar(select(func.count(JobRole.id))) or 0
        return jsonify(
            {
                "status": "ok",
                "database_backend": get_active_backend(),
                "active_job_roles": job_count,
                "classifier_cv_accuracy": classifier.cv_accuracy,
            }
        )

    @app.route("/api/jobs")
    def api_jobs():
        with session_scope() as db_session:
            jobs = load_active_jobs(db_session)
        return jsonify({"count": len(jobs), "jobs": jobs})

    @app.route("/api/dashboard/charts")
    @login_required
    def api_dashboard_charts():
        resume_id = request.args.get("resume_id", type=int)
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                return jsonify({"has_data": False})

            skills_list = [
                {
                    "skill_name": s.skill_name,
                    "category": s.category,
                    "is_programming_language": s.is_programming_language,
                    "proficiency_level": s.proficiency_level,
                }
                for s in resume.skills
            ]
            summary = summarize_skills(skills_list)
            top_matches = sorted(resume.matches, key=lambda m: m.rank_order)[:6]

            existing_counts = []
            missing_counts = []
            gap_labels = []
            for match in top_matches[:5]:
                matched = json.loads(match.matched_skills_json or "[]")
                missing = json.loads(match.missing_skills_json or "[]")
                gap_labels.append(match.job_role.role_name)
                existing_counts.append(len(matched))
                missing_counts.append(len(missing))

            return jsonify(
                {
                    "has_data": True,
                    "resume_id": resume.id,
                    "skill_distribution": {
                        "labels": list(summary["category_counts"].keys()),
                        "values": list(summary["category_counts"].values()),
                    },
                    "job_matches": {
                        "labels": [m.job_role.role_name for m in top_matches],
                        "scores": [round(m.overall_score, 1) for m in top_matches],
                        "tfidf_scores": [round(m.tfidf_cosine_score, 1) for m in top_matches],
                    },
                    "existing_vs_missing": {
                        "labels": gap_labels,
                        "existing": existing_counts,
                        "missing": missing_counts,
                    },
                    "proficiency_breakdown": {
                        "labels": list(summary["proficiency_counts"].keys()),
                        "values": list(summary["proficiency_counts"].values()),
                    },
                }
            )

    @app.route("/api/resumes/<int:resume_id>/analysis")
    @login_required
    def api_resume_analysis(resume_id: int):
        payload = _build_analysis_payload(g.user.id, resume_id)
        if payload is None:
            return jsonify({"error": "Resume not found."}), 404
        return jsonify(payload)

    @app.route("/api/resumes/<int:resume_id>/matches")
    @login_required
    def api_resume_matches(resume_id: int):
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            if resume is None:
                return jsonify({"error": "Resume not found."}), 404
            matches = [
                serialize_match_view(m)
                for m in sorted(resume.matches, key=lambda x: x.rank_order)
            ]
        return jsonify({"resume_id": resume_id, "count": len(matches), "matches": matches})

    @app.route("/api/skill-gap/<int:resume_id>/<int:job_role_id>")
    @login_required
    def api_skill_gap(resume_id: int, job_role_id: int):
        with session_scope() as db_session:
            resume = _get_owned_resume(db_session, g.user.id, resume_id, with_relations=True)
            job_role = db_session.scalars(
                select(JobRole)
                .options(joinedload(JobRole.description_record))
                .where(JobRole.id == job_role_id)
            ).first()
            if resume is None or job_role is None:
                return jsonify({"error": "Resume or job role not found."}), 404
            gap = analyze_and_store_skill_gap(db_session, resume, job_role)
            gap["analyzed_at"] = gap["analyzed_at"].isoformat()
        return jsonify(gap)

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    app.run(host=host, port=port, debug=Config.DEBUG)
