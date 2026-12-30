"""SQLAlchemy ORM models mapping 1-to-1 to all 12 tables in database/schema.sql."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all ORM entities."""


class User(Base):
    """1. users — registered candidates and administrators."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(190), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="candidate")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )

    profile: Mapped[CandidateProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    resumes: Mapped[list[Resume]] = relationship(
        back_populates="user", cascade="all, delete-orphan", order_by="desc(Resume.uploaded_at)"
    )
    history: Mapped[list[AnalysisHistory]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(AnalysisHistory.created_at)",
    )


class CandidateProfile(Base):
    """2. candidate_profiles — editable candidate profile metadata."""

    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    phone: Mapped[str | None] = mapped_column(String(40))
    location: Mapped[str | None] = mapped_column(String(150))
    headline: Mapped[str | None] = mapped_column(String(200))
    summary: Mapped[str | None] = mapped_column(Text)
    education_level: Mapped[str | None] = mapped_column(String(120))
    experience_years: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    linkedin_url: Mapped[str | None] = mapped_column(String(255))
    github_url: Mapped[str | None] = mapped_column(String(255))
    portfolio_url: Mapped[str | None] = mapped_column(String(255))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="profile")


class Resume(Base):
    """3. resumes — uploaded PDF resumes and structured NLP analysis summary."""

    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_name: Mapped[str | None] = mapped_column(String(150))
    candidate_email: Mapped[str | None] = mapped_column(String(190))
    candidate_phone: Mapped[str | None] = mapped_column(String(50))
    summary_snippet: Mapped[str | None] = mapped_column(Text)
    predicted_role: Mapped[str | None] = mapped_column(String(120))
    role_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    resume_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_words: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sections_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    projects_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    keywords_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    analysis_meta_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    user: Mapped[User] = relationship(back_populates="resumes")
    skills: Mapped[list[ExtractedSkill]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    education: Mapped[list[EducationDetail]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    experiences: Mapped[list[WorkExperience]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    certifications: Mapped[list[Certification]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    matches: Mapped[list[JobMatch]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="desc(JobMatch.overall_score)",
    )
    skill_gaps: Mapped[list[SkillGap]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    history_entries: Mapped[list[AnalysisHistory]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )


class ExtractedSkill(Base):
    """4. extracted_skills — technical skills & programming languages extracted from a resume."""

    __tablename__ = "extracted_skills"
    __table_args__ = (UniqueConstraint("resume_id", "skill_name", name="uq_resume_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    is_programming_language: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    frequency: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    proficiency_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Intermediate")
    context_snippet: Mapped[str | None] = mapped_column(String(300))

    resume: Mapped[Resume] = relationship(back_populates="skills")


class EducationDetail(Base):
    """5. education_details — parsed academic qualifications."""

    __tablename__ = "education_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    degree: Mapped[str] = mapped_column(String(150), nullable=False)
    field_of_study: Mapped[str | None] = mapped_column(String(150))
    institution: Mapped[str | None] = mapped_column(String(220))
    graduation_year: Mapped[str | None] = mapped_column(String(20))
    grade_or_gpa: Mapped[str | None] = mapped_column(String(40))
    raw_text: Mapped[str | None] = mapped_column(Text)

    resume: Mapped[Resume] = relationship(back_populates="education")


class WorkExperience(Base):
    """6. work_experience — parsed employment / internship entries."""

    __tablename__ = "work_experience"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_title: Mapped[str] = mapped_column(String(180), nullable=False)
    company: Mapped[str | None] = mapped_column(String(180))
    duration_text: Mapped[str | None] = mapped_column(String(100))
    start_year: Mapped[int | None] = mapped_column(Integer)
    end_year: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)

    resume: Mapped[Resume] = relationship(back_populates="experiences")


class Certification(Base):
    """7. certifications — parsed professional certifications and courses."""

    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    certification_name: Mapped[str] = mapped_column(String(220), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(150))
    issue_year: Mapped[str | None] = mapped_column(String(20))
    raw_text: Mapped[str | None] = mapped_column(Text)

    resume: Mapped[Resume] = relationship(back_populates="certifications")


class JobRole(Base):
    """8. job_roles — catalog of target job roles."""

    __tablename__ = "job_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    experience_level: Mapped[str] = mapped_column(String(60), nullable=False, default="Mid Level")
    salary_range: Mapped[str | None] = mapped_column(String(80))
    employment_type: Mapped[str] = mapped_column(String(50), nullable=False, default="Full-time")
    location: Mapped[str] = mapped_column(String(100), nullable=False, default="Remote / Hybrid")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    description_record: Mapped[JobDescription | None] = relationship(
        back_populates="job_role", uselist=False, cascade="all, delete-orphan"
    )
    matches: Mapped[list[JobMatch]] = relationship(
        back_populates="job_role", cascade="all, delete-orphan"
    )
    skill_gaps: Mapped[list[SkillGap]] = relationship(
        back_populates="job_role", cascade="all, delete-orphan"
    )


class JobDescription(Base):
    """9. job_descriptions — full descriptions, required skills, and eligibility criteria."""

    __tablename__ = "job_descriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[str | None] = mapped_column(Text)
    required_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    preferred_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    min_education: Mapped[str | None] = mapped_column(String(180))
    min_experience_years: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    eligibility_criteria: Mapped[str | None] = mapped_column(Text)
    keywords_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    job_role: Mapped[JobRole] = relationship(back_populates="description_record")


class JobMatch(Base):
    """10. job_matches — TF-IDF + Cosine Similarity & multi-factor compatibility scores."""

    __tablename__ = "job_matches"
    __table_args__ = (UniqueConstraint("resume_id", "job_role_id", name="uq_resume_job_match"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    tfidf_cosine_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    raw_cosine_similarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    skill_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    education_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    certification_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    project_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    eligibility_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Eligible")
    matched_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    missing_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    matched_keywords_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    rank_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    computed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    resume: Mapped[Resume] = relationship(back_populates="matches")
    job_role: Mapped[JobRole] = relationship(back_populates="matches")


class SkillGap(Base):
    """11. skill_gaps — cached skill gap comparisons between a resume and target job role."""

    __tablename__ = "skill_gaps"
    __table_args__ = (UniqueConstraint("resume_id", "job_role_id", name="uq_resume_job_gap"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    existing_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    missing_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    improve_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    recommended_skills_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    learning_suggestions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    readiness_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    resume: Mapped[Resume] = relationship(back_populates="skill_gaps")
    job_role: Mapped[JobRole] = relationship(back_populates="skill_gaps")


class AnalysisHistory(Base):
    """12. analysis_history — audit log of candidate resume analyses and screenings."""

    __tablename__ = "analysis_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(60), nullable=False, default="RESUME_ANALYZED")
    summary: Mapped[str] = mapped_column(String(300), nullable=False)
    top_job_role: Mapped[str | None] = mapped_column(String(120))
    top_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    skills_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    resume_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_utcnow)

    user: Mapped[User] = relationship(back_populates="history")
    resume: Mapped[Resume] = relationship(back_populates="history_entries")
