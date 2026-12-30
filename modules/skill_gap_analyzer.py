"""Skill gap analysis comparing extracted resume skills against a target job role."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import JobRole, Resume, SkillGap
from modules.sample_data import LEARNING_RESOURCES
from modules.skill_extractor import get_skill_category


def analyze_and_store_skill_gap(session: Session, resume: Resume, job_role: JobRole) -> dict:
    """Compare candidate skills vs target job requirements, persist to skill_gaps, and return analysis."""
    jd = job_role.description_record
    required_skills: list[str] = json.loads(jd.required_skills_json or "[]") if jd else []
    preferred_skills: list[str] = json.loads(jd.preferred_skills_json or "[]") if jd else []

    candidate_map = {s.skill_name.lower(): s for s in resume.skills}

    existing_skills: list[dict] = []
    missing_skills: list[dict] = []
    improve_skills: list[dict] = []
    recommended_skills: list[dict] = []

    for skill in required_skills:
        found = candidate_map.get(skill.lower())
        if found is not None:
            entry = {
                "skill": skill,
                "category": found.category,
                "importance": "Required",
                "proficiency": found.proficiency_level,
                "frequency": found.frequency,
            }
            existing_skills.append(entry)
            if found.proficiency_level == "Beginner" or (found.proficiency_level == "Intermediate" and found.frequency == 1):
                improve_skills.append(
                    {
                        "skill": skill,
                        "category": found.category,
                        "current_level": found.proficiency_level,
                        "target_level": "Advanced",
                        "reason": (
                            "Mentioned only briefly in your resume; strengthen it with project outcomes "
                            "and concrete technical depth."
                        ),
                    }
                )
        else:
            missing_skills.append(
                {
                    "skill": skill,
                    "category": get_skill_category(skill),
                    "priority": "High",
                    "importance": "Required",
                    "guidance": LEARNING_RESOURCES.get(
                        skill,
                        f"Study core {skill} fundamentals and demonstrate usage in a focused portfolio project.",
                    ),
                }
            )

    for skill in preferred_skills:
        found = candidate_map.get(skill.lower())
        if found is not None:
            existing_skills.append(
                {
                    "skill": skill,
                    "category": found.category,
                    "importance": "Preferred",
                    "proficiency": found.proficiency_level,
                    "frequency": found.frequency,
                }
            )
            if found.proficiency_level == "Beginner":
                improve_skills.append(
                    {
                        "skill": skill,
                        "category": found.category,
                        "current_level": found.proficiency_level,
                        "target_level": "Intermediate",
                        "reason": "Preferred bonus skill listed as introductory; deepen practical experience to stand out.",
                    }
                )
        else:
            recommended_skills.append(
                {
                    "skill": skill,
                    "category": get_skill_category(skill),
                    "priority": "Medium",
                    "importance": "Preferred",
                    "guidance": LEARNING_RESOURCES.get(
                        skill,
                        f"Adding {skill} can differentiate your profile for {job_role.role_name} openings.",
                    ),
                }
            )

    req_matched = sum(1 for s in existing_skills if s["importance"] == "Required")
    pref_matched = sum(1 for s in existing_skills if s["importance"] == "Preferred")
    req_ratio = req_matched / len(required_skills) if required_skills else 1.0
    pref_ratio = pref_matched / len(preferred_skills) if preferred_skills else 1.0
    readiness = round(min(100.0, req_ratio * 80.0 + pref_ratio * 20.0), 1)

    learning_suggestions = _build_learning_plan(
        role_name=job_role.role_name,
        missing_skills=missing_skills,
        improve_skills=improve_skills,
        recommended_skills=recommended_skills,
        resume=resume,
    )

    now = datetime.now(timezone.utc)
    gap_record = session.scalar(
        select(SkillGap).where(
            SkillGap.resume_id == resume.id,
            SkillGap.job_role_id == job_role.id,
        )
    )
    if gap_record is None:
        gap_record = SkillGap(
            resume_id=resume.id,
            job_role_id=job_role.id,
        )
        session.add(gap_record)

    gap_record.existing_skills_json = json.dumps(existing_skills)
    gap_record.missing_skills_json = json.dumps(missing_skills)
    gap_record.improve_skills_json = json.dumps(improve_skills)
    gap_record.recommended_skills_json = json.dumps(recommended_skills)
    gap_record.learning_suggestions_json = json.dumps(learning_suggestions)
    gap_record.readiness_percentage = readiness
    gap_record.analyzed_at = now
    session.flush()

    return {
        "resume_id": resume.id,
        "job_role_id": job_role.id,
        "role_name": job_role.role_name,
        "category": job_role.category,
        "required_count": len(required_skills),
        "preferred_count": len(preferred_skills),
        "matched_required_count": req_matched,
        "missing_required_count": len(missing_skills),
        "matched_preferred_count": pref_matched,
        "existing_skills": existing_skills,
        "missing_skills": missing_skills,
        "improve_skills": improve_skills,
        "recommended_skills": recommended_skills,
        "learning_suggestions": learning_suggestions,
        "readiness_percentage": readiness,
        "analyzed_at": now,
    }


def _build_learning_plan(
    *,
    role_name: str,
    missing_skills: list[dict],
    improve_skills: list[dict],
    recommended_skills: list[dict],
    resume: Resume,
) -> list[dict]:
    suggestions: list[dict] = []

    if missing_skills:
        top_missing = [m["skill"] for m in missing_skills[:3]]
        suggestions.append(
            {
                "title": f"Close High-Priority Core Gaps for {role_name}",
                "priority": "High",
                "detail": (
                    f"Focus first on {', '.join(top_missing)}. Build one end-to-end mini-project using these "
                    "technologies and highlight the measurable outcome on your resume."
                ),
            }
        )

    if improve_skills:
        top_improve = [s["skill"] for s in improve_skills[:3]]
        suggestions.append(
            {
                "title": "Deepen Existing Technical Skills",
                "priority": "Medium",
                "detail": (
                    f"You already reference {', '.join(top_improve)}, but only briefly. Move them from your "
                    "Skills list into Experience/Projects bullets with concrete metrics and responsibilities."
                ),
            }
        )

    if recommended_skills:
        top_rec = [r["skill"] for r in recommended_skills[:4]]
        suggestions.append(
            {
                "title": "Add Differentiating Preferred Skills",
                "priority": "Low",
                "detail": (
                    f"To stand out among other {role_name} applicants, consider learning "
                    f"{', '.join(top_rec)} next."
                ),
            }
        )

    meta = json.loads(resume.analysis_meta_json or "{}")
    for tip in meta.get("improvement_tips", [])[:2]:
        suggestions.append(
            {
                "title": "Profile & Resume Polish",
                "priority": "Profile",
                "detail": tip,
            }
        )

    if not suggestions:
        suggestions.append(
            {
                "title": f"Strong Alignment for {role_name}",
                "priority": "Ready",
                "detail": "Your resume covers the required skill set well. Tailor project bullet points to the exact job description keywords before applying.",
            }
        )

    return suggestions
