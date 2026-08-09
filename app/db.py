from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


engine = None
SessionLocal = sessionmaker(autoflush=False, expire_on_commit=False)

TERM_COLUMN_MIGRATIONS = {
    "term_zh": "TEXT NOT NULL DEFAULT ''",
    "acronym_expansion_zh": "TEXT NOT NULL DEFAULT ''",
    "definition_zh": "TEXT NOT NULL DEFAULT ''",
    "extended_definition_zh": "TEXT NOT NULL DEFAULT ''",
    "related_terms_zh": "TEXT NOT NULL DEFAULT ''",
    "synonyms_zh": "TEXT NOT NULL DEFAULT ''",
    "is_disabled": "INTEGER NOT NULL DEFAULT 0",
    "needs_review": "INTEGER NOT NULL DEFAULT 0",
    "issue_count": "INTEGER NOT NULL DEFAULT 0",
    "issue_summary": "TEXT NOT NULL DEFAULT ''",
    "review_notes": "TEXT NOT NULL DEFAULT ''",
    "last_reported_at": "DATETIME",
}

PRACTICE_QUESTION_COLUMN_MIGRATIONS = {
    "detailed_explanation": "TEXT NOT NULL DEFAULT ''",
    "detailed_explanation_zh": "TEXT NOT NULL DEFAULT ''",
    "option_a_explanation": "TEXT NOT NULL DEFAULT ''",
    "option_b_explanation": "TEXT NOT NULL DEFAULT ''",
    "option_c_explanation": "TEXT NOT NULL DEFAULT ''",
    "option_d_explanation": "TEXT NOT NULL DEFAULT ''",
    "option_a_explanation_zh": "TEXT NOT NULL DEFAULT ''",
    "option_b_explanation_zh": "TEXT NOT NULL DEFAULT ''",
    "option_c_explanation_zh": "TEXT NOT NULL DEFAULT ''",
    "option_d_explanation_zh": "TEXT NOT NULL DEFAULT ''",
    "is_disabled": "INTEGER NOT NULL DEFAULT 0",
    "needs_review": "INTEGER NOT NULL DEFAULT 0",
    "issue_count": "INTEGER NOT NULL DEFAULT 0",
    "issue_summary": "TEXT NOT NULL DEFAULT ''",
    "review_notes": "TEXT NOT NULL DEFAULT ''",
    "last_reported_at": "DATETIME",
    "ai_enriched_at": "DATETIME",
    "translation_status": "VARCHAR(30) NOT NULL DEFAULT 'legacy'",
    "translation_model": "VARCHAR(80) NOT NULL DEFAULT ''",
    "translation_prompt_version": "VARCHAR(40) NOT NULL DEFAULT ''",
    "termbase_version": "VARCHAR(40) NOT NULL DEFAULT ''",
    "qa_validator_version": "VARCHAR(40) NOT NULL DEFAULT ''",
    "qa_status": "VARCHAR(30) NOT NULL DEFAULT 'unverified'",
    "qa_reasons": "TEXT NOT NULL DEFAULT ''",
    "reviewed_by": "VARCHAR(80) NOT NULL DEFAULT ''",
    "reviewed_at": "DATETIME",
    "translation_run_id": "INTEGER",
}

QUESTION_TRANSLATION_SNAPSHOT_COLUMN_MIGRATIONS = {
    "batch_id": "INTEGER",
    "review_status": "VARCHAR(30) NOT NULL DEFAULT 'pending'",
    "review_notes": "TEXT NOT NULL DEFAULT ''",
    "reviewed_at": "DATETIME",
}


def init_db(database_url: str) -> None:
    global engine
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, connect_args=connect_args)

    if database_url.startswith("sqlite"):
        from sqlalchemy import event
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.close()

    SessionLocal.configure(bind=engine)

    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    run_migrations(database_url)


def get_session():
    if engine is None:
        raise RuntimeError("Database has not been initialized.")
    return SessionLocal()


def run_migrations(database_url: str) -> None:
    if engine is None or not database_url.startswith("sqlite"):
        return

    with engine.begin() as connection:
        apply_column_migrations(connection, "terms", TERM_COLUMN_MIGRATIONS)
        apply_column_migrations(connection, "practice_questions", PRACTICE_QUESTION_COLUMN_MIGRATIONS)
        apply_column_migrations(
            connection,
            "question_translation_snapshots",
            QUESTION_TRANSLATION_SNAPSHOT_COLUMN_MIGRATIONS,
        )
        ensure_quiz_attempt_indexes(connection)
        ensure_translation_indexes(connection)


def apply_column_migrations(connection, table_name: str, column_migrations: dict[str, str]) -> None:
    rows = connection.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()
    existing_columns = {row[1] for row in rows}
    for column_name, column_type in column_migrations.items():
        if column_name in existing_columns:
            continue
        connection.exec_driver_sql(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")


def ensure_quiz_attempt_indexes(connection) -> None:
    index_statements = [
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempts_learner_key ON quiz_attempts (learner_key)",
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempts_created_at ON quiz_attempts (created_at)",
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempt_items_attempt_id ON quiz_attempt_items (attempt_id)",
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempt_items_kind_item ON quiz_attempt_items (question_kind, item_id)",
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempt_items_domain_slug ON quiz_attempt_items (domain_slug)",
        "CREATE INDEX IF NOT EXISTS ix_quiz_attempt_items_bank_slug ON quiz_attempt_items (bank_slug)",
    ]
    for statement in index_statements:
        connection.exec_driver_sql(statement)


def ensure_translation_indexes(connection) -> None:
    statements = [
        "CREATE INDEX IF NOT EXISTS ix_practice_questions_translation_status ON practice_questions (translation_status)",
        "CREATE INDEX IF NOT EXISTS ix_practice_questions_qa_status ON practice_questions (qa_status)",
        "CREATE INDEX IF NOT EXISTS ix_practice_questions_reviewed_at ON practice_questions (reviewed_at)",
        "CREATE INDEX IF NOT EXISTS ix_translation_snapshots_batch_id ON question_translation_snapshots (batch_id)",
        "CREATE INDEX IF NOT EXISTS ix_translation_snapshots_review_status ON question_translation_snapshots (review_status)",
    ]
    for statement in statements:
        connection.exec_driver_sql(statement)
