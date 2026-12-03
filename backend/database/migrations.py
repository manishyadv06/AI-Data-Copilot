"""
Database migrations using raw SQL ALTER TABLE statements.
Idempotent — safe to run multiple times.
"""
import logging
from sqlalchemy import text
from backend.database.connection import engine

logger = logging.getLogger("backend.database.migrations")

MIGRATIONS = [
    # User model: add auth columns
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS hashed_password VARCHAR(255) DEFAULT '' NOT NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20) DEFAULT 'user' NOT NULL",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE NOT NULL",

    # AgentRun: add user_id
    "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # GeneratedSQL: add user_id
    "ALTER TABLE generated_sql ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # GeneratedPipeline: add user_id
    "ALTER TABLE generated_pipelines ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # GeneratedModel: add user_id
    "ALTER TABLE generated_models ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # GeneratedDBT: add user_id
    "ALTER TABLE generated_dbt ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # QualityReport: add user_id
    "ALTER TABLE quality_reports ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # ProfilingReport: add user_id
    "ALTER TABLE profiling_reports ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # MetadataCatalog: add user_id
    "ALTER TABLE metadata_catalogs ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",

    # GeneratedDocumentation: add user_id
    "ALTER TABLE generated_documentation ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",
]


def run_migrations():
    """Execute all pending ALTER TABLE migrations."""
    with engine.connect() as conn:
        for sql in MIGRATIONS:
            try:
                conn.execute(text(sql))
                conn.commit()
            except Exception as e:
                logger.warning(f"Migration skipped (may already exist): {e}")
                conn.rollback()
    logger.info(f"Ran {len(MIGRATIONS)} migration statements.")
