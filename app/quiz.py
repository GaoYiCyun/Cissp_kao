from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .domain_map import DOMAIN_NAME_BY_SLUG, classify_term
from .models import PracticeQuestion, QuestionBank, QuizAttempt, QuizAttemptItem, Term

QUIZ_SOURCE_OPTIONS = [
    {"value": "pdf", "label": "PDF 題庫"},
]

ANSWER_MODE_OPTIONS = [
    {"value": "batch", "label": "批次作答"},
    {"value": "instant", "label": "快速模式"},
]

FOCUS_MODE_OPTIONS = [
    {"value": "random", "label": "隨機出題"},
    {"value": "frequent_mistakes", "label": "常錯題優先"},
    {"value": "most_seen", "label": "高頻題優先"},
    {"value": "weak_areas", "label": "弱項優先"},
]

HISTORY_WINDOW_OPTIONS = [
    {"value": "all", "label": "歷來"},
    {"value": "7", "label": "最近 7 天"},
    {"value": "30", "label": "最近 30 天"},
]

STREAK_THRESHOLD_OPTIONS = [
    {"value": "0", "label": "不限連錯"},
    {"value": "2", "label": "連錯 2 次以上"},
    {"value": "5", "label": "連錯 5 次以上"},
]

MISTAKE_SCOPE_OPTIONS = [
    {"value": "strict", "label": "只出做錯過的題目"},
    {"value": "smart", "label": "錯題優先，不足再補新題"},
]

ISSUE_TYPE_OPTIONS = [
    {"value": "translation", "label": "翻譯不自然或不精確"},
    {"value": "question_bug", "label": "題幹內容有誤"},
    {"value": "option_bug", "label": "選項內容有誤"},
    {"value": "answer_bug", "label": "正確答案有誤"},
    {"value": "ocr_format", "label": "OCR / 格式錯亂"},
]

AUTO_DISABLE_ISSUE_TYPES = {"question_bug", "option_bug", "answer_bug", "ocr_format"}
VALID_ANSWER_KEYS = ("A", "B", "C", "D")


def practice_question_quiz_filters() -> list:
    return [
        PracticeQuestion.prompt != "",
        PracticeQuestion.prompt_zh != "",
        PracticeQuestion.option_a != "",
        PracticeQuestion.option_b != "",
        PracticeQuestion.option_c != "",
        PracticeQuestion.option_d != "",
        PracticeQuestion.option_a_zh != "",
        PracticeQuestion.option_b_zh != "",
        PracticeQuestion.option_c_zh != "",
        PracticeQuestion.option_d_zh != "",
        PracticeQuestion.answer_key.in_(VALID_ANSWER_KEYS),
        PracticeQuestion.detailed_explanation_zh != "",
        PracticeQuestion.option_a_explanation_zh != "",
        PracticeQuestion.option_b_explanation_zh != "",
        PracticeQuestion.option_c_explanation_zh != "",
        PracticeQuestion.option_d_explanation_zh != "",
        PracticeQuestion.is_disabled.is_(False),
        PracticeQuestion.needs_review.is_(False),
    ]


def build_quiz_refs(
    session: Session,
    *,
    count: int,
    source_mode: str,
    focus_mode: str = "random",
    learner_key: str = "",
    domain_slug: str | None = None,
    bank_slug: str | None = None,
    history_window_days: int | None = None,
    min_incorrect_streak: int = 0,
    mistake_scope: str = "strict",
) -> list[dict]:
    if source_mode == "glossary":
        return build_glossary_quiz_refs(
            session,
            count=count,
            focus_mode=focus_mode,
            learner_key=learner_key,
            domain_slug=domain_slug,
            history_window_days=history_window_days,
            min_incorrect_streak=min_incorrect_streak,
            mistake_scope=mistake_scope,
        )
    if source_mode == "pdf":
        return build_pdf_quiz_refs(
            session,
            count=count,
            focus_mode=focus_mode,
            learner_key=learner_key,
            bank_slug=bank_slug,
            history_window_days=history_window_days,
            min_incorrect_streak=min_incorrect_streak,
            mistake_scope=mistake_scope,
        )
    if source_mode == "mixed":
        glossary_count = count // 2
        pdf_count = count - glossary_count
        refs = build_glossary_quiz_refs(
            session,
            count=glossary_count,
            focus_mode=focus_mode,
            learner_key=learner_key,
            domain_slug=domain_slug,
            history_window_days=history_window_days,
            min_incorrect_streak=min_incorrect_streak,
            mistake_scope=mistake_scope,
        )
        refs.extend(
            build_pdf_quiz_refs(
                session,
                count=pdf_count,
                focus_mode=focus_mode,
                learner_key=learner_key,
                bank_slug=bank_slug,
                history_window_days=history_window_days,
                min_incorrect_streak=min_incorrect_streak,
                mistake_scope=mistake_scope,
            )
        )
        random.shuffle(refs)
        return refs[:count]
    return []


def build_glossary_quiz_refs(
    session: Session,
    *,
    count: int,
    focus_mode: str,
    learner_key: str,
    domain_slug: str | None = None,
    history_window_days: int | None = None,
    min_incorrect_streak: int = 0,
    mistake_scope: str = "strict",
) -> list[dict]:
    target_domain = domain_slug
    if focus_mode == "weak_areas" and not target_domain:
        target_domain = find_weakest_glossary_domain(
            session,
            learner_key,
            recent_days=history_window_days,
        )

    base_stmt = select(Term).where(
        Term.definition != "",
        Term.is_disabled.is_(False),
        Term.needs_review.is_(False),
    )
    if target_domain:
        base_stmt = base_stmt.where(Term.domain_slug == target_domain)

    ranked_ids: list[int] = []
    if focus_mode in {"frequent_mistakes", "most_seen"}:
        ranked_ids = fetch_ranked_history_item_ids(
            session,
            learner_key=learner_key,
            question_kind="glossary",
            rank_mode=focus_mode,
            limit=count * 8,
            domain_slug=target_domain or "",
            recent_days=history_window_days,
            min_incorrect_streak=min_incorrect_streak,
        )

    ranked_terms = fetch_terms_by_ranked_ids(session, ranked_ids, target_domain=target_domain)
    random_terms = []
    if focus_mode != "frequent_mistakes" or mistake_scope != "strict":
        random_terms = session.scalars(base_stmt.order_by(func.random()).limit(count * 10)).all()

    refs: list[dict] = []
    seen_terms: set[str] = set()
    for term in ranked_terms + random_terms:
        normalized = term.term.casefold()
        if normalized in seen_terms:
            continue

        distractor_stmt = select(Term).where(
            Term.id != term.id,
            Term.definition != "",
            Term.is_disabled.is_(False),
            Term.needs_review.is_(False),
        )
        if target_domain:
            distractor_stmt = distractor_stmt.where(Term.domain_slug == target_domain)
        distractors = session.scalars(distractor_stmt.order_by(func.random()).limit(40)).all()

        deduped_distractors: list[Term] = []
        seen_distractors: set[str] = set()
        for item in distractors:
            key = item.term.casefold()
            if key == normalized or key in seen_distractors:
                continue
            seen_distractors.add(key)
            deduped_distractors.append(item)

        if len(deduped_distractors) < 3:
            continue

        sampled = random.sample(deduped_distractors, 3)
        option_terms = sampled + [term]
        random.shuffle(option_terms)
        refs.append(
            {
                "kind": "glossary",
                "item_id": term.id,
                "option_ids": [item.id for item in option_terms],
            }
        )
        seen_terms.add(normalized)
        if len(refs) >= count:
            break

    return refs


def build_pdf_quiz_refs(
    session: Session,
    *,
    count: int | None,
    focus_mode: str,
    learner_key: str,
    bank_slug: str | None = None,
    history_window_days: int | None = None,
    min_incorrect_streak: int = 0,
    mistake_scope: str = "strict",
) -> list[dict]:
    target_bank_slug = bank_slug
    if focus_mode == "weak_areas" and not target_bank_slug:
        target_bank_slug = find_weakest_practice_bank(
            session,
            learner_key,
            recent_days=history_window_days,
        )

    base_stmt = (
        select(PracticeQuestion)
        .join(QuestionBank, PracticeQuestion.bank_id == QuestionBank.id)
        .where(*practice_question_quiz_filters())
    )
    if target_bank_slug:
        base_stmt = base_stmt.where(QuestionBank.slug == target_bank_slug)

    ranked_ids: list[int] = []
    if focus_mode in {"frequent_mistakes", "most_seen"}:
        ranked_ids = fetch_ranked_history_item_ids(
            session,
            learner_key=learner_key,
            question_kind="practice",
            rank_mode=focus_mode,
            limit=(count * 8) if count is not None else 100000,
            bank_slug=target_bank_slug or "",
            recent_days=history_window_days,
            min_incorrect_streak=min_incorrect_streak,
        )

    ranked_questions = fetch_practice_questions_by_ranked_ids(session, ranked_ids, target_bank_slug=target_bank_slug)
    random_questions = []
    if focus_mode != "frequent_mistakes" or mistake_scope != "strict":
        random_stmt = base_stmt.order_by(func.random())
        if count is not None:
            random_stmt = random_stmt.limit(count * 10)
        random_questions = session.scalars(random_stmt).all()

    selected: list[PracticeQuestion] = []
    seen_ids: set[int] = set()
    for question in ranked_questions + random_questions:
        if question.id in seen_ids:
            continue
        seen_ids.add(question.id)
        selected.append(question)
        if count is not None and len(selected) >= count:
            break

    return [{"kind": "practice", "item_id": question.id} for question in selected]


def fetch_ranked_history_item_ids(
    session: Session,
    *,
    learner_key: str,
    question_kind: str,
    rank_mode: str,
    limit: int,
    domain_slug: str = "",
    bank_slug: str = "",
    recent_days: int | None = None,
    min_incorrect_streak: int = 0,
) -> list[int]:
    metrics = collect_history_metrics(
        session,
        learner_key=learner_key,
        question_kind=question_kind,
        domain_slug=domain_slug,
        bank_slug=bank_slug,
        recent_days=recent_days,
    )
    if not metrics:
        return []

    ranked_items: list[tuple[tuple, int]] = []
    for item_id, metric in metrics.items():
        if min_incorrect_streak and metric["current_streak"] < min_incorrect_streak:
            continue
        if rank_mode == "frequent_mistakes":
            if metric["incorrect"] <= 0:
                continue
            sort_key = (
                metric["incorrect"],
                metric["current_streak"],
                metric["seen"],
                metric["latest_seen"],
            )
        elif rank_mode == "most_seen":
            sort_key = (
                metric["seen"],
                metric["current_streak"],
                metric["incorrect"],
                metric["latest_seen"],
            )
        else:
            continue
        ranked_items.append((sort_key, item_id))

    ranked_items.sort(reverse=True)
    return [item_id for _, item_id in ranked_items[:limit]]


def collect_history_metrics(
    session: Session,
    *,
    learner_key: str,
    question_kind: str,
    domain_slug: str = "",
    bank_slug: str = "",
    recent_days: int | None = None,
) -> dict[int, dict]:
    if not learner_key:
        return {}

    stmt = (
        select(
            QuizAttemptItem.item_id,
            QuizAttemptItem.is_correct,
            QuizAttemptItem.created_at,
        )
        .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
        .where(
            QuizAttempt.learner_key == learner_key,
            QuizAttemptItem.question_kind == question_kind,
        )
        .order_by(QuizAttemptItem.created_at.desc(), QuizAttemptItem.id.desc())
    )
    if domain_slug:
        stmt = stmt.where(QuizAttemptItem.domain_slug == domain_slug)
    if bank_slug:
        stmt = stmt.where(QuizAttemptItem.bank_slug == bank_slug)
    if recent_days:
        cutoff = datetime.utcnow() - timedelta(days=recent_days)
        stmt = stmt.where(QuizAttemptItem.created_at >= cutoff)

    metrics: dict[int, dict] = {}
    streak_closed: set[int] = set()
    for item_id, is_correct, created_at in session.execute(stmt):
        metric = metrics.setdefault(
            item_id,
            {
                "seen": 0,
                "incorrect": 0,
                "current_streak": 0,
                "latest_seen": created_at,
            },
        )
        metric["seen"] += 1
        if not is_correct:
            metric["incorrect"] += 1

        if item_id in streak_closed:
            continue
        if is_correct:
            streak_closed.add(item_id)
            continue
        metric["current_streak"] += 1

    return metrics


def fetch_terms_by_ranked_ids(session: Session, ranked_ids: list[int], *, target_domain: str | None = None) -> list[Term]:
    if not ranked_ids:
        return []
    stmt = select(Term).where(
        Term.id.in_(ranked_ids),
        Term.definition != "",
        Term.is_disabled.is_(False),
        Term.needs_review.is_(False),
    )
    if target_domain:
        stmt = stmt.where(Term.domain_slug == target_domain)
    rows = session.scalars(stmt).all()
    by_id = {item.id: item for item in rows}
    return [by_id[item_id] for item_id in ranked_ids if item_id in by_id]


def fetch_practice_questions_by_ranked_ids(
    session: Session,
    ranked_ids: list[int],
    *,
    target_bank_slug: str | None = None,
) -> list[PracticeQuestion]:
    if not ranked_ids:
        return []
    stmt = (
        select(PracticeQuestion)
        .join(QuestionBank, PracticeQuestion.bank_id == QuestionBank.id)
        .where(PracticeQuestion.id.in_(ranked_ids), *practice_question_quiz_filters())
    )
    if target_bank_slug:
        stmt = stmt.where(QuestionBank.slug == target_bank_slug)
    rows = session.scalars(stmt).all()
    by_id = {item.id: item for item in rows}
    return [by_id[item_id] for item_id in ranked_ids if item_id in by_id]


def find_weakest_glossary_domain(
    session: Session,
    learner_key: str,
    *,
    recent_days: int | None = None,
) -> str | None:
    if not learner_key:
        return None
    stmt = (
        select(
            QuizAttemptItem.domain_slug,
            func.count().label("seen"),
            func.sum(case((QuizAttemptItem.is_correct.is_(False), 1), else_=0)).label("incorrect"),
        )
        .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
        .where(
            QuizAttempt.learner_key == learner_key,
            QuizAttemptItem.question_kind == "glossary",
            QuizAttemptItem.domain_slug != "",
        )
        .group_by(QuizAttemptItem.domain_slug)
    )
    if recent_days:
        cutoff = datetime.utcnow() - timedelta(days=recent_days)
        stmt = stmt.where(QuizAttemptItem.created_at >= cutoff)

    weakest_slug = None
    weakest_score = None
    for slug, seen, incorrect in session.execute(stmt):
        accuracy = 0.0 if not seen else (seen - (incorrect or 0)) / seen
        score = (accuracy, -(seen or 0), slug)
        if weakest_score is None or score < weakest_score:
            weakest_score = score
            weakest_slug = slug
    return weakest_slug


def find_weakest_practice_bank(
    session: Session,
    learner_key: str,
    *,
    recent_days: int | None = None,
) -> str | None:
    if not learner_key:
        return None
    stmt = (
        select(
            QuizAttemptItem.bank_slug,
            func.count().label("seen"),
            func.sum(case((QuizAttemptItem.is_correct.is_(False), 1), else_=0)).label("incorrect"),
        )
        .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
        .where(
            QuizAttempt.learner_key == learner_key,
            QuizAttemptItem.question_kind == "practice",
            QuizAttemptItem.bank_slug != "",
        )
        .group_by(QuizAttemptItem.bank_slug)
    )
    if recent_days:
        cutoff = datetime.utcnow() - timedelta(days=recent_days)
        stmt = stmt.where(QuizAttemptItem.created_at >= cutoff)

    weakest_slug = None
    weakest_score = None
    for slug, seen, incorrect in session.execute(stmt):
        accuracy = 0.0 if not seen else (seen - (incorrect or 0)) / seen
        score = (accuracy, -(seen or 0), slug)
        if weakest_score is None or score < weakest_score:
            weakest_score = score
            weakest_slug = slug
    return weakest_slug


def classify_practice_question_domain_slug(question: PracticeQuestion) -> str:
    haystack = " ".join(
        part
        for part in [
            question.prompt,
            question.option_a,
            question.option_b,
            question.option_c,
            question.option_d,
            question.explanation,
            question.detailed_explanation,
        ]
        if part
    )
    return classify_term(question.prompt, haystack)


def classify_practice_question_domain_name(question: PracticeQuestion) -> str:
    slug = classify_practice_question_domain_slug(question)
    return DOMAIN_NAME_BY_SLUG.get(slug, slug)


def hydrate_questions(session: Session, refs: list[dict]) -> list[dict]:
    term_ids: set[int] = set()
    practice_ids: list[int] = []

    for ref in refs:
        if ref["kind"] == "glossary":
            term_ids.add(ref["item_id"])
            term_ids.update(ref["option_ids"])
        elif ref["kind"] == "practice":
            practice_ids.append(ref["item_id"])

    terms = session.scalars(select(Term).where(Term.id.in_(term_ids))).all() if term_ids else []
    term_by_id = {term.id: term for term in terms}

    practice_questions = (
        session.scalars(select(PracticeQuestion).join(QuestionBank).where(PracticeQuestion.id.in_(practice_ids))).all()
        if practice_ids
        else []
    )
    practice_by_id = {item.id: item for item in practice_questions}

    hydrated: list[dict] = []
    for ref in refs:
        if ref["kind"] == "glossary":
            hydrated_question = hydrate_glossary_question(ref, term_by_id)
        else:
            hydrated_question = hydrate_practice_question(ref, practice_by_id)
        if hydrated_question:
            hydrated.append(hydrated_question)
    return hydrated


def hydrate_glossary_question(ref: dict, term_by_id: dict[int, Term]) -> dict | None:
    term = term_by_id.get(ref["item_id"])
    if term is None or term.is_disabled or term.needs_review:
        return None

    option_terms = [term_by_id.get(option_id) for option_id in ref["option_ids"]]
    if any(item is None for item in option_terms):
        return None
    if any(item.is_disabled or item.needs_review for item in option_terms):
        return None

    options = []
    correct_option_key = ""
    for letter, option_term in zip(VALID_ANSWER_KEYS, option_terms):
        options.append(
            {
                "key": letter,
                "label_en": option_term.term,
                "label_zh": option_term.term_zh,
                "value": str(option_term.id),
            }
        )
        if option_term.id == term.id:
            correct_option_key = letter

    return {
        "question_token": f"g-{term.id}",
        "kind": "glossary",
        "item_id": term.id,
        "question_number": term.id,
        "prompt_en": term.definition,
        "prompt_zh": term.definition_zh,
        "answer_label_en": term.term,
        "answer_label_zh": term.term_zh,
        "correct_option_key": correct_option_key,
        "options": options,
        "explanation_en": (
            f"The correct term is {term.term}. This question is generated from the glossary definition. "
            f"Reference: {term.authority or 'source glossary entry'}."
        ),
        "explanation_zh": (
            f"正確答案是 {term.term_zh or term.term}。這題是依照術語定義產生，"
            f"建議搭配原始來源條目一起記憶。參考來源：{term.authority or '術語來源條目'}。"
        ),
        "show_option_explanations": False,
        "domain_slug": term.domain_slug,
        "domain_name": DOMAIN_NAME_BY_SLUG.get(term.domain_slug, term.domain_slug),
        "authority": term.authority,
        "bank_label": "術語題庫",
        "bank_slug": "",
        "issue_count": term.issue_count,
        "needs_review": term.needs_review,
    }


def hydrate_practice_question(ref: dict, practice_by_id: dict[int, PracticeQuestion]) -> dict | None:
    question = practice_by_id.get(ref["item_id"])
    if question is None or question.is_disabled or question.needs_review:
        return None

    options = []
    for letter in VALID_ANSWER_KEYS:
        text = getattr(question, f"option_{letter.lower()}")
        if not text:
            continue
        options.append(
            {
                "key": letter,
                "label_en": text,
                "label_zh": getattr(question, f"option_{letter.lower()}_zh"),
                "value": letter,
                "explanation_en": getattr(question, f"option_{letter.lower()}_explanation"),
                "explanation_zh": getattr(question, f"option_{letter.lower()}_explanation_zh"),
            }
        )

    answer_option = next((item for item in options if item["key"] == question.answer_key), None)
    if answer_option is None:
        return None

    domain_slug = classify_practice_question_domain_slug(question)
    return {
        "question_token": f"p-{question.id}",
        "kind": "practice",
        "item_id": question.id,
        "question_number": question.question_number,
        "prompt_en": question.prompt,
        "prompt_zh": question.prompt_zh,
        "answer_label_en": answer_option["label_en"],
        "answer_label_zh": answer_option["label_zh"],
        "correct_option_key": question.answer_key,
        "options": options,
        "explanation_en": question.detailed_explanation or question.explanation,
        "explanation_zh": question.detailed_explanation_zh or question.explanation_zh,
        "show_option_explanations": True,
        "domain_slug": domain_slug,
        "domain_name": DOMAIN_NAME_BY_SLUG.get(domain_slug, domain_slug),
        "authority": question.source_reference,
        "bank_label": question.bank.name,
        "bank_slug": question.bank.slug,
        "issue_count": question.issue_count,
        "needs_review": question.needs_review,
    }


def grade_quiz(
    questions: list[dict],
    submitted_answers: dict[str, str],
    uncertain_tokens: set[str] | None = None,
) -> tuple[int, list[dict]]:
    scored_questions: list[dict] = []
    score = 0
    uncertain_tokens = uncertain_tokens or set()

    for index, question in enumerate(questions, start=1):
        selected = submitted_answers.get(question["question_token"], "")
        is_correct = selected == question["correct_option_key"]
        is_uncertain = question["question_token"] in uncertain_tokens
        if is_correct:
            score += 1

        option_by_key = {item["key"]: item for item in question["options"]}
        selected_option = option_by_key.get(selected)
        answer_option = option_by_key.get(question["correct_option_key"])
        options_with_state = []
        for option in question["options"]:
            options_with_state.append(
                {
                    **option,
                    "is_selected": option["key"] == selected,
                    "is_correct_option": option["key"] == question["correct_option_key"],
                }
            )

        scored_questions.append(
            {
                **question,
                "index": index,
                "selected": selected,
                "selected_label_en": selected_option["label_en"] if selected_option else selected or "未作答",
                "selected_label_zh": selected_option["label_zh"] if selected_option else "",
                "answer_label_en": answer_option["label_en"] if answer_option else question["answer_label_en"],
                "answer_label_zh": answer_option["label_zh"] if answer_option else question["answer_label_zh"],
                "options": options_with_state,
                "is_correct": is_correct,
                "is_uncertain": is_uncertain,
                "needs_review": (not is_correct) or is_uncertain,
            }
        )

    return score, scored_questions
