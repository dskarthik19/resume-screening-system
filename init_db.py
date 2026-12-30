"""CLI script to create all database tables and seed sample job roles/descriptions."""

from __future__ import annotations

import logging

from config import Config
from database.db import get_active_backend, init_engine, seed_sample_jobs
from database.models import JobRole
from database.db import session_scope
from sqlalchemy import func, select


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    _, backend = init_engine(Config)
    inserted = seed_sample_jobs()
    with session_scope() as session:
        job_count = session.scalar(select(func.count(JobRole.id))) or 0
    print(f"Database initialized successfully using backend: {backend}")
    print(f"Active job roles in database: {job_count} (newly inserted: {inserted})")
    if backend == "sqlite-fallback":
        print(
            "NOTE: MySQL Server was not reachable, so SQLite dev fallback was initialized. "
            "To use MySQL, start MySQL Server, run database/schema.sql, and set credentials in .env."
        )


if __name__ == "__main__":
    main()
