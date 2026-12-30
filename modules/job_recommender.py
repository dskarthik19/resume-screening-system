"""Job recommendation service orchestrating DB jobs, JobMatcher, and persistence."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from database.models import JobMatch, JobRole, Resume
from models.job_matching import JobMatcher


def load_active_jobs(session: Session) -> list[dict]:
    """Load all active job roles joined with their job descriptions."""
    rows = session.scalars(
        select(JobRole)
        .options(joinedload(JobRole.description_record))
        .where(JobRole.is_active.is_(True))
        .order_by(JobRole.role_name)
    ).all()

    jobs: list[dict] = []
    for role in rows:
        jd = role.description_record
        if jd is None:
            continue
        jobs.append(
            {
                "id": role.id,
                "role_name": role.role_name,
                "category": role.category,
                "experience_level": role.experience_level,
                "salary_range": role.salary_range,
                "employment_type": role.employment_type,
                "location": role.location,
                "description": jd.description,
                "responsibilities": jd.responsibilities or "",
                "required_skills": json.loads(jd.required_skills_json or "[]"),
                "preferred_skills": json.loads(jd.preferred_skills_json or "[]"),
                "min_education": jd.min_education or "",
                "min_experience_years": float(jd.min_experience_years or 0.0),
                "eligibility_criteria": jd.eligibility_criteria or "",
                "keywords_text": jd.keywords_text or "",
            }
        )
    return jobs


def compute_and_store_job_matches(session: Session, resume: Resume) -> list[JobMatch]:
    """Run TF-IDF + Cosine Similarity matching for a resume and save ranked results in job_matches."""
    jobs = load_active_jobs(session)
    if not jobs:
        return []

    candidate_skills = [
        {
            "skill_name": s.skill_name,
            "category": s.category,
            "proficiency_level": s.proficiency_level,
            "frequency": s.frequency,
        }
        for s in resume.skills
    ]
    education_entries = [{"degree": e.degree, "field_of_study": e.field_of_study} for e in resume.education]
    certifications = [{"certification_name": c.certification_name, "issuer": c.issuer} for c in resume.certifications]
    projects = json.loads(resume.projects_json or "[]")
    meta = json.loads(resume.analysis_meta_json or "{}")
    experience_years = float(meta.get("estimated_experience_years", 0.0) or 0.0)

    matcher = JobMatcher()
    ranked = matcher.match_resume_to_jobs(
        resume_cleaned_text=resume.cleaned_text,
        candidate_skills=candidate_skills,
        education_entries=education_entries,
        experience_years=experience_years,
        certifications=certifications,
        projects=projects,
        jobs=jobs,
    )

    session.execute(delete(JobMatch).where(JobMatch.resume_id == resume.id))
    now = datetime.now(timezone.utc)

    saved: list[JobMatch] = []
    for item in ranked:
        match_row = JobMatch(
            resume_id=resume.id,
            job_role_id=item["job_role_id"],
            overall_score=item["overall_score"],
            tfidf_cosine_score=item["tfidf_cosine_score"],
            raw_cosine_similarity=item["raw_cosine_similarity"],
            skill_match_score=item["skill_match_score"],
            education_score=item["education_score"],
            experience_score=item["experience_score"],
            certification_score=item["certification_score"],
            project_score=item["project_score"],
            eligibility_status=item["eligibility_status"],
            matched_skills_json=json.dumps(item["matched_skills"]),
            missing_skills_json=json.dumps(item["missing_skills"]),
            matched_keywords_json=json.dumps(item["matched_keywords"]),
            explanation=item["explanation"],
            rank_order=item["rank_order"],
            computed_at=now,
        )
        session.add(match_row)
        saved.append(match_row)

    session.flush()
    return saved


def serialize_match_view(match: JobMatch) -> dict:
    """Convert a JobMatch ORM instance with joined JobRole/JobDescription into a template-friendly dict."""
    role = match.job_role
    jd = role.description_record
    return {
        "match_id": match.id,
        "job_role_id": role.id,
        "role_name": role.role_name,
        "category": role.category,
        "experience_level": role.experience_level,
        "salary_range": role.salary_range,
        "employment_type": role.employment_type,
        "location": role.location,
        "description": jd.description if jd else "",
        "responsibilities": jd.responsibilities if jd else "",
        "required_skills": json.loads(jd.required_skills_json or "[]") if jd else [],
        "preferred_skills": json.loads(jd.preferred_skills_json or "[]") if jd else [],
        "min_education": jd.min_education if jd else "",
        "min_experience_years": jd.min_experience_years if jd else 0.0,
        "eligibility_criteria": jd.eligibility_criteria if jd else "",
        "overall_score": round(match.overall_score, 1),
        "tfidf_cosine_score": round(match.tfidf_cosine_score, 1),
        "raw_cosine_similarity": round(match.raw_cosine_similarity, 4),
        "skill_match_score": round(match.skill_match_score, 1),
        "education_score": round(match.education_score, 1),
        "experience_score": round(match.experience_score, 1),
        "certification_score": round(match.certification_score, 1),
        "project_score": round(match.project_score, 1),
        "eligibility_status": match.eligibility_status,
        "matched_skills": json.loads(match.matched_skills_json or "[]"),
        "missing_skills": json.loads(match.missing_skills_json or "[]"),
        "matched_keywords": json.loads(match.matched_keywords_json or "[]"),
        "explanation": match.explanation,
        "rank_order": match.rank_order,
    }
