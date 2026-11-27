"""
Idempotent Versioned Schema Migration Service.
Ensures existing SQLite/SQL databases cleanly receive additive columns and tables
on startup without altering or deleting existing UN Comtrade historical rows.
"""
from datetime import datetime, timezone
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.utils.logger import logger


MIGRATIONS = [
    ("2026_11_01_users_is_active", "Add is_active boolean flag to users table"),
    ("2026_11_02_enterprise_tables", "Verify schema_migrations, revoked_tokens, audit_logs, saved_scenarios, watchlist_items"),
]


def run_migrations(engine: Engine) -> None:
    """Applies pending idempotent additive schema upgrades and records them in schema_migrations."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    with engine.begin() as conn:
        if "users" in tables:
            user_cols = {col["name"] for col in inspector.get_columns("users")}
            if "is_active" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"))
                logger.info("[MIGRATION] Added 'users.is_active' column.")

        # Re-read tables in case schema_migrations was just created by Base.metadata.create_all
        tables = set(inspect(conn).get_table_names())
        if "schema_migrations" in tables:
            existing = {
                row[0]
                for row in conn.execute(text("SELECT version FROM schema_migrations")).fetchall()
            }
            now = datetime.now(timezone.utc)
            for version, desc in MIGRATIONS:
                if version not in existing:
                    conn.execute(
                        text(
                            "INSERT INTO schema_migrations (version, description, applied_at) "
                            "VALUES (:version, :description, :applied_at)"
                        ),
                        {"version": version, "description": desc, "applied_at": now},
                    )
                    logger.info(f"[MIGRATION] Recorded applied migration {version}: {desc}")
