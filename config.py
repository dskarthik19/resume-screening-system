"""Application configuration for AI-Powered Resume Screening and Job Recommendation System."""

import os
import secrets
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration supporting MySQL (primary) and SQLite fallback for local dev/testing."""

    APP_NAME = "AI-Powered Resume Screening & Job Recommendation System"
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _as_bool(os.environ.get("FLASK_DEBUG"), default=False)

    # Session & security hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # Upload settings
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    SAMPLES_FOLDER = str(BASE_DIR / "samples")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf"}

    # ML artifact storage
    MODEL_DIR = str(BASE_DIR / "models")
    CLASSIFIER_PATH = str(BASE_DIR / "models" / "role_classifier.joblib")

    # Database settings (MySQL primary)
    DB_ENGINE = os.environ.get("DB_ENGINE", "mysql").strip().lower()
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "resume_screening_db")
    MYSQL_CONNECT_TIMEOUT = int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "3"))

    # Optional explicit SQLite path (used only when DB_ENGINE=sqlite or fallback enabled)
    SQLITE_PATH = os.environ.get(
        "SQLITE_PATH", str(BASE_DIR / "database" / "resume_screening_dev.db")
    )
    ALLOW_SQLITE_FALLBACK = _as_bool(os.environ.get("ALLOW_SQLITE_FALLBACK"), default=True)

    @classmethod
    def mysql_uri(cls) -> str:
        """Build SQLAlchemy MySQL connection URI using PyMySQL."""
        explicit_url = os.environ.get("DATABASE_URL")
        if explicit_url:
            return explicit_url
        user = quote_plus(cls.MYSQL_USER)
        password = quote_plus(cls.MYSQL_PASSWORD)
        auth = f"{user}:{password}" if cls.MYSQL_PASSWORD else user
        return f"mysql+pymysql://{auth}@{cls.MYSQL_HOST}:{cls.MYSQL_PORT}/{cls.MYSQL_DB}?charset=utf8mb4"

    @classmethod
    def sqlite_uri(cls) -> str:
        """Build SQLAlchemy SQLite URI for local development when MySQL server is unavailable."""
        db_path = Path(cls.SQLITE_PATH).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path.as_posix()}"


class TestingConfig(Config):
    """Isolated configuration for automated test runs."""

    TESTING = True
    SECRET_KEY = "test-secret-key-not-for-production"
    DB_ENGINE = "sqlite"
    ALLOW_SQLITE_FALLBACK = True
