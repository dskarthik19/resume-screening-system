"""Database connection factory, table creation, and sample job seeding."""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, event, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, scoped_session, sessionmaker

from config import Config
from database.models import Base, JobDescription, JobRole
from modules.sample_data import SAMPLE_JOBS

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_session_factory: scoped_session | None = None
_active_backend: str = "uninitialized"


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def _create_mysql_engine(config_cls: type[Config]) -> Engine:
    uri = config_cls.mysql_uri()
    engine = create_engine(
        uri,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": config_cls.MYSQL_CONNECT_TIMEOUT},
        future=True,
    )
    # Probe connection immediately so unavailable MySQL fails fast or falls back cleanly.
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return engine


def _create_sqlite_engine(config_cls: type[Config]) -> Engine:
    uri = config_cls.sqlite_uri()
    engine = create_engine(
        uri,
        connect_args={"check_same_thread": False},
        future=True,
    )
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def init_engine(config_cls: type[Config] = Config) -> tuple[Engine, str]:
    """Initialize SQLAlchemy engine using MySQL (primary) or SQLite fallback if configured."""
    global _engine, _session_factory, _active_backend

    preferred = config_cls.DB_ENGINE

    if preferred == "sqlite":
        engine = _create_sqlite_engine(config_cls)
        backend = "sqlite"
    else:
        try:
            engine = _create_mysql_engine(config_cls)
            backend = "mysql"
            logger.info("Connected to MySQL database '%s'.", config_cls.MYSQL_DB)
        except OperationalError as exc:
            if not config_cls.ALLOW_SQLITE_FALLBACK:
                raise RuntimeError(
                    f"Unable to connect to MySQL ({config_cls.MYSQL_HOST}:{config_cls.MYSQL_PORT}/"
                    f"{config_cls.MYSQL_DB}). Verify MySQL Server is running and .env credentials "
                    "are correct."
                ) from exc
            logger.warning(
                "MySQL server unreachable at %s:%s (%s). Using local SQLite dev database at %s. "
                "Start MySQL and configure .env to switch back to MySQL.",
                config_cls.MYSQL_HOST,
                config_cls.MYSQL_PORT,
                exc.orig,
                config_cls.SQLITE_PATH,
            )
            engine = _create_sqlite_engine(config_cls)
            backend = "sqlite-fallback"

    _engine = engine
    _active_backend = backend
    _session_factory = scoped_session(
        sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    )

    Base.metadata.create_all(bind=engine)
    seed_sample_jobs()
    return engine, backend


def get_active_backend() -> str:
    """Return active database backend label ('mysql', 'sqlite', or 'sqlite-fallback')."""
    return _active_backend


def get_engine() -> Engine:
    if _engine is None:
        init_engine()
    assert _engine is not None
    return _engine


def get_session() -> Session:
    if _session_factory is None:
        init_engine()
    assert _session_factory is not None
    return _session_factory()


def remove_session() -> None:
    if _session_factory is not None:
        _session_factory.remove()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional scope around a series of database operations."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise


def seed_sample_jobs() -> int:
    """Idempotently populate job_roles and job_descriptions from modules.sample_data."""
    inserted = 0
    with session_scope() as session:
        existing_roles = {
            name: role
            for name, role in session.execute(select(JobRole.role_name, JobRole)).all()
        }
        for job in SAMPLE_JOBS:
            role = existing_roles.get(job["role_name"])
            if role is None:
                role = JobRole(
                    role_name=job["role_name"],
                    category=job["category"],
                    experience_level=job["experience_level"],
                    salary_range=job["salary_range"],
                    employment_type=job["employment_type"],
                    location=job["location"],
                    is_active=True,
                )
                session.add(role)
                session.flush()
                inserted += 1

            if role.description_record is None:
                jd = JobDescription(
                    job_role_id=role.id,
                    description=job["description"],
                    responsibilities=job["responsibilities"],
                    required_skills_json=json.dumps(job["required_skills"]),
                    preferred_skills_json=json.dumps(job["preferred_skills"]),
                    min_education=job["min_education"],
                    min_experience_years=job["min_experience_years"],
                    eligibility_criteria=job["eligibility_criteria"],
                    keywords_text=job["keywords_text"],
                )
                session.add(jd)
    return inserted
