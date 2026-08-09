from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    license_note: Mapped[str] = mapped_column(Text, nullable=False)
    citation_note: Mapped[str] = mapped_column(Text, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    terms: Mapped[list["Term"]] = relationship(back_populates="source")
    question_banks: Mapped[list["QuestionBank"]] = relationship(back_populates="source")


class Term(Base):
    __tablename__ = "terms"
    __table_args__ = (
        UniqueConstraint("source_id", "term", "authority", name="uq_terms_source_term_authority"),
        Index("ix_terms_domain_slug", "domain_slug"),
        Index("ix_terms_term", "term"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), nullable=False)
    term: Mapped[str] = mapped_column(String(300), nullable=False)
    term_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    acronym_expansion: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    acronym_expansion_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    definition_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extended_definition: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extended_definition_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    related_terms: Mapped[str] = mapped_column(Text, default="", nullable=False)
    related_terms_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    synonyms: Mapped[str] = mapped_column(Text, default="", nullable=False)
    synonyms_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    authority: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    source_url: Mapped[str] = mapped_column(String(600), default="", nullable=False)
    domain_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    is_disabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    issue_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    issue_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    last_reported_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    source: Mapped["Source"] = relationship(back_populates="terms")


class QuestionBank(Base):
    __tablename__ = "question_banks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"), nullable=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    question_type: Mapped[str] = mapped_column(String(40), default="multiple_choice", nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    source_path: Mapped[str] = mapped_column(String(600), default="", nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    source: Mapped["Source | None"] = relationship(back_populates="question_banks")
    questions: Mapped[list["PracticeQuestion"]] = relationship(back_populates="bank")


class PracticeQuestion(Base):
    __tablename__ = "practice_questions"
    __table_args__ = (
        UniqueConstraint("bank_id", "question_number", name="uq_practice_questions_bank_number"),
        Index("ix_practice_questions_bank_id", "bank_id"),
        Index("ix_practice_questions_number", "question_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bank_id: Mapped[int] = mapped_column(ForeignKey("question_banks.id"), nullable=False)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    option_d: Mapped[str] = mapped_column(Text, nullable=False)
    option_a_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_b_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_c_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_d_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    answer_key: Mapped[str] = mapped_column(String(1), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detailed_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detailed_explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_a_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_b_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_c_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_d_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_a_explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_b_explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_c_explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    option_d_explanation_zh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_reference: Mapped[str] = mapped_column(String(600), default="", nullable=False)
    source_page: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_disabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    issue_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    issue_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    last_reported_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ai_enriched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    translation_status: Mapped[str] = mapped_column(String(30), default="legacy", nullable=False)
    translation_model: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    translation_prompt_version: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    termbase_version: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    qa_validator_version: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    qa_status: Mapped[str] = mapped_column(String(30), default="unverified", nullable=False)
    qa_reasons: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewed_by: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    translation_run_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    bank: Mapped["QuestionBank"] = relationship(back_populates="questions")


class TranslationRun(Base):
    __tablename__ = "translation_runs"
    __table_args__ = (Index("ix_translation_runs_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_type: Mapped[str] = mapped_column(String(30), default="benchmark", nullable=False)
    model: Mapped[str] = mapped_column(String(80), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False)
    termbase_version: Mapped[str] = mapped_column(String(40), nullable=False)
    qa_validator_version: Mapped[str] = mapped_column(String(40), nullable=False)
    sample_seed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="running", nullable=False)
    usage_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    report_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    error_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    snapshots: Mapped[list["QuestionTranslationSnapshot"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    batches: Mapped[list["TranslationBatch"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="TranslationBatch.batch_number"
    )


class TranslationBatch(Base):
    __tablename__ = "translation_batches"
    __table_args__ = (
        UniqueConstraint("run_id", "batch_number", name="uq_translation_batch_run_number"),
        Index("ix_translation_batches_run_status", "run_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("translation_runs.id"), nullable=False)
    batch_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="generating", nullable=False)
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    usage_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    run: Mapped["TranslationRun"] = relationship(back_populates="batches")
    snapshots: Mapped[list["QuestionTranslationSnapshot"]] = relationship(back_populates="batch")


class QuestionTranslationSnapshot(Base):
    __tablename__ = "question_translation_snapshots"
    __table_args__ = (
        UniqueConstraint("run_id", "question_id", name="uq_translation_snapshot_run_question"),
        Index("ix_translation_snapshots_question_id", "question_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("translation_runs.id"), nullable=False)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("translation_batches.id"), nullable=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("practice_questions.id"), nullable=False)
    source_json: Mapped[str] = mapped_column(Text, nullable=False)
    current_json: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_json: Mapped[str] = mapped_column(Text, nullable=False)
    qa_status: Mapped[str] = mapped_column(String(30), default="unverified", nullable=False)
    qa_reasons: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    semantic_review_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    review_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    review_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    run: Mapped["TranslationRun"] = relationship(back_populates="snapshots")
    batch: Mapped["TranslationBatch | None"] = relationship(back_populates="snapshots")


class TranslationBenchmarkReview(Base):
    __tablename__ = "translation_benchmark_reviews"
    __table_args__ = (
        UniqueConstraint("report_name", "question_id", name="uq_benchmark_review_report_question"),
        Index("ix_benchmark_reviews_report_name", "report_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_name: Mapped[str] = mapped_column(String(255), nullable=False)
    question_id: Mapped[int] = mapped_column(Integer, nullable=False)
    verdict: Mapped[str] = mapped_column(String(30), nullable=False)
    reason_tags: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewed_by: Mapped[str] = mapped_column(String(80), default="admin", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class QuestionIssue(Base):
    __tablename__ = "question_issues"
    __table_args__ = (
        Index("ix_question_issues_target", "question_kind", "item_id"),
        Index("ix_question_issues_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    item_id: Mapped[int] = mapped_column(Integer, nullable=False)
    issue_type: Mapped[str] = mapped_column(String(60), nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class LearnerAccount(Base):
    __tablename__ = "learner_accounts"
    __table_args__ = (
        Index("ix_learner_accounts_username", "username"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        Index("ix_quiz_attempts_learner_key", "learner_key"),
        Index("ix_quiz_attempts_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    learner_key: Mapped[str] = mapped_column(String(80), nullable=False)
    source_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    answer_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    focus_mode: Mapped[str] = mapped_column(String(30), default="random", nullable=False)
    domain_slug: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    bank_slug: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    quiz_size: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    items: Mapped[list["QuizAttemptItem"]] = relationship(back_populates="attempt", cascade="all, delete-orphan")


class QuizAttemptItem(Base):
    __tablename__ = "quiz_attempt_items"
    __table_args__ = (
        Index("ix_quiz_attempt_items_attempt_id", "attempt_id"),
        Index("ix_quiz_attempt_items_kind_item", "question_kind", "item_id"),
        Index("ix_quiz_attempt_items_domain_slug", "domain_slug"),
        Index("ix_quiz_attempt_items_bank_slug", "bank_slug"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("quiz_attempts.id"), nullable=False)
    question_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    item_id: Mapped[int] = mapped_column(Integer, nullable=False)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    domain_slug: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    bank_slug: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    bank_label: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    selected_key: Mapped[str] = mapped_column(String(8), default="", nullable=False)
    correct_key: Mapped[str] = mapped_column(String(8), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    attempt: Mapped["QuizAttempt"] = relationship(back_populates="items")
