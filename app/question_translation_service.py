from __future__ import annotations

import json
import os
from datetime import datetime

from openai import OpenAI

from .models import PracticeQuestion
from .translation import (
    QA_VALIDATOR_VERSION,
    clean_text,
    extract_approved_terminology,
    normalize_zh_text,
    termbase_version,
    validate_question_translation,
    validate_question_translation_warnings,
)

MODEL_DEFAULT = "gpt-5.6-luna"
REVIEW_MODEL = "gpt-5.6-sol"
PROMPT_VERSION = "question-translation-web-2026-08-04.1"
PRICING_SOURCE_URL = "https://developers.openai.com/api/docs/pricing"
PRICING_VERIFIED_ON = "2026-08-05"
DEFAULT_USD_TWD_RATE = 32.37
DEFAULT_USD_TWD_RATE_DATE = "2026-08-05"
EXCHANGE_RATE_SOURCE_URL = "https://rate.bot.com.tw/xrt?Lang=en-US"
BATCH_SIZE = 10
USAGE_PHASES = ("translation", "initial_review", "repair", "re_review")
FIELDS = (
    ("prompt", "prompt_zh"),
    ("option_a", "option_a_zh"),
    ("option_b", "option_b_zh"),
    ("option_c", "option_c_zh"),
    ("option_d", "option_d_zh"),
    ("explanation", "explanation_zh"),
)
MODEL_PRICING = {
    "gpt-5.6-luna": {
        "input_usd_per_million": 0.20,
        "cached_input_usd_per_million": 0.02,
        "output_usd_per_million": 1.20,
    },
    "gpt-5.6-terra": {
        "input_usd_per_million": 2.00,
        "cached_input_usd_per_million": 0.20,
        "output_usd_per_million": 12.00,
    },
    "gpt-5.6-sol": {
        "input_usd_per_million": 5.00,
        "cached_input_usd_per_million": 0.50,
        "output_usd_per_million": 30.00,
    },
}


def model_options() -> tuple[dict, ...]:
    return (
        {
            "id": "gpt-5.6-luna",
            "label": "GPT-5.6 Luna（低成本，建議）",
            "description": "負責初翻與定向修復；每 10 題另由 Sol Agent 獨立審核。",
        },
        {
            "id": "gpt-5.6-terra",
            "label": "GPT-5.6 Terra（較高品質）",
            "description": "適合難題與修復，但 input 與 output 單價均為 Luna 的十倍。",
        },
    )


def empty_usage() -> dict[str, int]:
    return {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "total_tokens": 0}


def add_usage(total: dict[str, int], item: dict[str, int]) -> None:
    for key in empty_usage():
        total[key] = int(total.get(key, 0)) + int(item.get(key, 0))


def record_model_usage(metadata: dict, model: str, usage: dict[str, int]) -> None:
    add_usage(metadata.setdefault("usage", empty_usage()), usage)
    usage_by_model = metadata.setdefault("usage_by_model", {})
    add_usage(usage_by_model.setdefault(model, empty_usage()), usage)


def record_phase_usage(metadata: dict, phase: str, model: str, usage: dict[str, int]) -> None:
    if phase not in USAGE_PHASES:
        raise ValueError(f"Unknown usage phase: {phase}")
    record_model_usage(metadata, model, usage)
    usage_by_phase = metadata.setdefault("usage_by_phase", {})
    add_usage(usage_by_phase.setdefault(phase, empty_usage()), usage)
    metadata.setdefault("model_by_phase", {})[phase] = model


def response_usage(response) -> dict[str, int]:
    usage = getattr(response, "usage", None)
    input_details = getattr(usage, "input_tokens_details", None)
    return {
        "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "cached_input_tokens": int(getattr(input_details, "cached_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
        "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
    }


def pricing_snapshot(model: str) -> dict:
    pricing = MODEL_PRICING[model]
    return {
        "model": model,
        "service_tier": "standard",
        "context_tier": "short",
        **pricing,
        "source_url": PRICING_SOURCE_URL,
        "verified_on": PRICING_VERIFIED_ON,
    }


def currency_snapshot() -> dict:
    raw_rate = os.getenv("USD_TWD_RATE", str(DEFAULT_USD_TWD_RATE)).strip()
    try:
        rate = float(raw_rate)
    except ValueError:
        rate = DEFAULT_USD_TWD_RATE
    if rate <= 0:
        rate = DEFAULT_USD_TWD_RATE
    return {
        "usd_twd_rate": rate,
        "rate_date": os.getenv("USD_TWD_RATE_DATE", DEFAULT_USD_TWD_RATE_DATE).strip()
        or DEFAULT_USD_TWD_RATE_DATE,
        "source_url": os.getenv("USD_TWD_RATE_SOURCE_URL", EXCHANGE_RATE_SOURCE_URL).strip()
        or EXCHANGE_RATE_SOURCE_URL,
        "basis": "Bank of Taiwan USD spot selling rate",
    }


def convert_usd_to_twd(cost_usd: float, currency: dict) -> float:
    return round(float(cost_usd) * float(currency["usd_twd_rate"]), 4)


def calculate_cost_usd(usage: dict[str, int], pricing: dict) -> float:
    cached = min(int(usage.get("cached_input_tokens", 0)), int(usage.get("input_tokens", 0)))
    uncached = max(int(usage.get("input_tokens", 0)) - cached, 0)
    output = int(usage.get("output_tokens", 0))
    cost = (
        uncached * float(pricing["input_usd_per_million"])
        + cached * float(pricing["cached_input_usd_per_million"])
        + output * float(pricing["output_usd_per_million"])
    ) / 1_000_000
    return round(cost, 8)


def refresh_cost_forecast(metadata: dict) -> dict:
    usage = metadata.setdefault("usage", empty_usage())
    generated = int(metadata.get("generated_count", 0))
    reviewed = int(metadata.get("reviewed_count", 0))
    total = int(metadata.get("total_items", 0))
    usage_by_model = metadata.get("usage_by_model") or {}
    usage_by_phase = metadata.get("usage_by_phase") or {}
    pricing_by_model = metadata.get("pricing_by_model") or {}
    model_by_phase = metadata.get("model_by_phase") or {}
    currency = metadata.setdefault("currency", currency_snapshot())
    if usage_by_model and pricing_by_model:
        cost_by_model = {
            model: calculate_cost_usd(model_usage, pricing_by_model[model])
            for model, model_usage in usage_by_model.items()
            if model in pricing_by_model
        }
        actual_cost = round(sum(cost_by_model.values()), 8)
    else:
        cost_by_model = {metadata["pricing"]["model"]: calculate_cost_usd(usage, metadata["pricing"])}
        actual_cost = sum(cost_by_model.values())
    metadata["cost_by_model"] = cost_by_model
    metadata["actual_cost_usd"] = actual_cost
    metadata["actual_cost_twd"] = convert_usd_to_twd(actual_cost, currency)

    cost_by_phase = {}
    for phase in USAGE_PHASES:
        model = model_by_phase.get(phase)
        if model in pricing_by_model:
            cost_by_phase[phase] = calculate_cost_usd(
                usage_by_phase.get(phase, empty_usage()), pricing_by_model[model]
            )
        else:
            cost_by_phase[phase] = 0.0
    metadata["cost_by_phase"] = cost_by_phase
    metadata["cost_by_phase_twd"] = {
        phase: convert_usd_to_twd(cost, currency) for phase, cost in cost_by_phase.items()
    }
    if generated <= 0 or total <= 0:
        metadata["forecast"] = None
        return metadata

    projected_usage_by_phase = {}
    projected_cost_by_phase = {}
    missing_basis_phases = []
    for phase in USAGE_PHASES:
        basis = generated if phase == "translation" else reviewed
        phase_usage = usage_by_phase.get(phase, empty_usage())
        if basis <= 0:
            projected_usage_by_phase[phase] = empty_usage()
            projected_cost_by_phase[phase] = 0.0
            missing_basis_phases.append(phase)
            continue
        projected_usage_by_phase[phase] = {
            key: round(int(phase_usage.get(key, 0)) / basis * total) for key in empty_usage()
        }
        model = model_by_phase.get(phase)
        projected_cost_by_phase[phase] = (
            calculate_cost_usd(projected_usage_by_phase[phase], pricing_by_model[model])
            if model in pricing_by_model
            else 0.0
        )

    projected_usage = {
        key: sum(item[key] for item in projected_usage_by_phase.values()) for key in empty_usage()
    }
    projected_cost = round(sum(projected_cost_by_phase.values()), 8)
    projected_cost_by_phase_twd = {
        phase: convert_usd_to_twd(cost, currency)
        for phase, cost in projected_cost_by_phase.items()
    }
    projected_cost_by_model = {}
    projected_usage_by_model = {}
    for phase, phase_usage in projected_usage_by_phase.items():
        model = model_by_phase.get(phase)
        if not model:
            continue
        add_usage(projected_usage_by_model.setdefault(model, empty_usage()), phase_usage)
    for model, model_usage in projected_usage_by_model.items():
        if model in pricing_by_model:
            projected_cost_by_model[model] = calculate_cost_usd(
                model_usage, pricing_by_model[model]
            )
    projected_remaining = round(max(projected_cost - actual_cost, 0), 8)
    metadata["forecast"] = {
        "basis_generated_items": generated,
        "basis_reviewed_items": reviewed,
        "missing_basis_phases": missing_basis_phases,
        "average_input_tokens": round(usage["input_tokens"] / generated, 1),
        "average_cached_input_tokens": round(usage["cached_input_tokens"] / generated, 1),
        "average_output_tokens": round(usage["output_tokens"] / generated, 1),
        "average_total_tokens": round(usage["total_tokens"] / generated, 1),
        "average_cost_usd": round(actual_cost / generated, 8),
        "projected_usage": projected_usage,
        "projected_usage_by_phase": projected_usage_by_phase,
        "projected_usage_by_model": projected_usage_by_model,
        "projected_cost_by_phase": projected_cost_by_phase,
        "projected_cost_by_phase_twd": projected_cost_by_phase_twd,
        "projected_cost_by_model": projected_cost_by_model,
        "projected_total_cost_usd": projected_cost,
        "projected_remaining_cost_usd": projected_remaining,
        "projected_total_cost_twd": convert_usd_to_twd(projected_cost, currency),
        "projected_remaining_cost_twd": convert_usd_to_twd(projected_remaining, currency),
    }
    return metadata


def build_run_metadata(*, bank_slug: str, mode: str, model: str, question_ids: list[int]) -> dict:
    metadata = {
        "schema_version": 2,
        "bank_slug": bank_slug,
        "mode": mode,
        "batch_size": BATCH_SIZE,
        "question_ids": question_ids,
        "total_items": len(question_ids),
        "generated_count": 0,
        "reviewed_count": 0,
        "approved_count": 0,
        "rejected_count": 0,
        "usage": empty_usage(),
        "usage_by_model": {model: empty_usage(), REVIEW_MODEL: empty_usage()},
        "usage_by_phase": {phase: empty_usage() for phase in USAGE_PHASES},
        "model_by_phase": {
            "translation": model,
            "initial_review": REVIEW_MODEL,
            "repair": model,
            "re_review": REVIEW_MODEL,
        },
        "pricing": pricing_snapshot(model),
        "pricing_by_model": {
            model: pricing_snapshot(model),
            REVIEW_MODEL: pricing_snapshot(REVIEW_MODEL),
        },
        "review_model": REVIEW_MODEL,
        "actual_cost_usd": 0.0,
        "actual_cost_twd": 0.0,
        "currency": currency_snapshot(),
        "forecast": None,
    }
    return metadata


def parse_metadata(raw: str) -> dict:
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    if not isinstance(payload, dict):
        return {}
    translator_model = (payload.get("pricing") or {}).get("model")
    if translator_model in MODEL_PRICING:
        payload.setdefault("review_model", REVIEW_MODEL)
        payload.setdefault(
            "pricing_by_model",
            {
                translator_model: pricing_snapshot(translator_model),
                REVIEW_MODEL: pricing_snapshot(REVIEW_MODEL),
            },
        )
        if not payload.get("usage_by_model"):
            payload["usage_by_model"] = {
                translator_model: dict(payload.get("usage") or empty_usage()),
                REVIEW_MODEL: empty_usage(),
            }
        payload.setdefault(
            "model_by_phase",
            {
                "translation": translator_model,
                "initial_review": REVIEW_MODEL,
                "repair": translator_model,
                "re_review": REVIEW_MODEL,
            },
        )
        if not payload.get("usage_by_phase"):
            reviewer_usage = dict(
                payload["usage_by_model"].get(REVIEW_MODEL) or empty_usage()
            )
            payload["usage_by_phase"] = {
                "translation": dict(
                    payload["usage_by_model"].get(translator_model) or empty_usage()
                ),
                "initial_review": reviewer_usage,
                "repair": empty_usage(),
                "re_review": empty_usage(),
            }
            payload["phase_usage_migrated"] = bool(reviewer_usage.get("total_tokens"))
        else:
            for phase in USAGE_PHASES:
                payload["usage_by_phase"].setdefault(phase, empty_usage())
        payload.setdefault("currency", currency_snapshot())
        payload["schema_version"] = 2
    return payload


def question_source(question: PracticeQuestion) -> dict[str, str]:
    return {
        "prompt": question.prompt,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "answer_key": question.answer_key,
        "explanation": question.explanation,
    }


def current_translation(question: PracticeQuestion) -> dict[str, str]:
    return {target: clean_text(getattr(question, target, "")) for _, target in FIELDS}


def translation_schema(fields: list[str] | None = None) -> dict:
    selected = fields or [target for _, target in FIELDS]
    properties = {field: {"type": "string"} for field in selected}
    if fields is None:
        properties["notes"] = {"type": "string"}
        selected = [*selected, "notes"]
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": selected,
    }


def call_json(
    client: OpenAI,
    *,
    model: str,
    system: str,
    payload: dict,
    schema_name: str,
    schema: dict,
    effort: str = "none",
) -> tuple[dict, dict[str, int]]:
    response = client.responses.create(
        model=model,
        store=False,
        reasoning={"effort": effort},
        max_output_tokens=2400,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "verbosity": "low",
            "format": {"type": "json_schema", "name": schema_name, "schema": schema, "strict": True},
        },
    )
    if not response.output_text:
        raise RuntimeError(f"{schema_name} returned no output: {response.status}")
    return json.loads(response.output_text), response_usage(response)


def validate_candidate(question: PracticeQuestion, candidate: dict) -> tuple[dict, dict]:
    source = {target: clean_text(getattr(question, source_name, "")) for source_name, target in FIELDS}
    translation = {
        target: normalize_zh_text(candidate.get(target, ""), field_name=target)
        for _, target in FIELDS
    }
    return (
        validate_question_translation(source, translation),
        validate_question_translation_warnings(translation),
    )


def generate_candidate(client: OpenAI, *, model: str, question: PracticeQuestion) -> tuple[dict, dict, dict, dict]:
    source = question_source(question)
    terminology = extract_approved_terminology([str(value) for value in source.values()])
    system = (
        "Translate CISSP multiple-choice content into precise Taiwan Traditional Chinese. Preserve every condition, "
        "negation, answer distinction, command, path, law, standard, acronym, brand, and proper noun. Follow the "
        "provided terminology modes exactly. Translate only source meaning: do not add teaching content or repair "
        "factual/source defects. Keep intentionally incorrect distractors incorrect. Remove only citation metadata. "
        "Use natural exam wording and return only the requested JSON."
    )
    candidate, usage = call_json(
        client,
        model=model,
        system=system,
        payload={"source": source, "approved_terminology": terminology},
        schema_name="practice_question_web_translation",
        schema=translation_schema(),
    )
    candidate = {
        **candidate,
        **{
            target: normalize_zh_text(candidate.get(target, ""), field_name=target)
            for _, target in FIELDS
        },
    }
    failures, warnings = validate_candidate(question, candidate)
    if not failures:
        return candidate, usage, failures, warnings

    repair_fields = sorted(failures)
    repaired, repair_usage = call_json(
        client,
        model=model,
        system=(
            "Repair only the listed failed Traditional Chinese translation fields. Preserve correct fields and source "
            "answer logic. Do not remove required English commands, paths, standards, acronyms, brands, or proper "
            "nouns. Do not add facts. Return only repaired fields."
        ),
        payload={
            "source": source,
            "candidate": candidate,
            "fields_to_fix": repair_fields,
            "qa_failures": failures,
            "approved_terminology": terminology,
        },
        schema_name="practice_question_web_translation_repair",
        schema=translation_schema(repair_fields),
    )
    add_usage(usage, repair_usage)
    candidate.update(
        {
            field: normalize_zh_text(value, field_name=field)
            for field, value in repaired.items()
        }
    )
    failures, warnings = validate_candidate(question, candidate)
    return candidate, usage, failures, warnings


def batch_review_schema() -> dict:
    item = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "question_id": {"type": "integer"},
            "score": {"type": "integer", "minimum": 1, "maximum": 5},
            "decision": {"type": "string", "enum": ["approve", "repair", "reject"]},
            "source_status": {"type": "string", "enum": ["valid", "suspect", "unresolvable"]},
            "issues": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
            "fields_to_fix": {
                "type": "array",
                "items": {"type": "string", "enum": [target for _, target in FIELDS]},
                "maxItems": 6,
            },
            "reason": {"type": "string"},
        },
        "required": [
            "question_id",
            "score",
            "decision",
            "source_status",
            "issues",
            "fields_to_fix",
            "reason",
        ],
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {"reviews": {"type": "array", "items": item, "minItems": 1, "maxItems": BATCH_SIZE}},
        "required": ["reviews"],
    }


def review_candidates(
    client: OpenAI,
    *,
    rows: list[dict],
    model: str = REVIEW_MODEL,
) -> tuple[dict[int, dict], dict[str, int]]:
    payload_rows = [
        {
            "question_id": row["question"].id,
            "source": question_source(row["question"]),
            "candidate": row["candidate"],
            "qa_failures": row.get("failures", {}),
            "qa_warnings": row.get("warnings", {}),
        }
        for row in rows
    ]
    result, usage = call_json(
        client,
        model=model,
        effort="low",
        system=(
            "You are the independent release-gate reviewer for Taiwan Traditional Chinese CISSP translations. "
            "Review each candidate only against its English source. Approve only with score 5, source_status valid, "
            "no issues, complete semantic fidelity, unchanged negation and answer distinctions, correct security "
            "terminology, and natural Taiwan usage. Required English commands, paths, laws, standards, acronyms, "
            "brands, and proper nouns are valid. Use repair only for localized translation defects and list exact "
            "fields. Reject when the English source, answer key, option structure, or factual basis is suspect or "
            "cannot be safely resolved. Do not reward polished wording that changes meaning."
        ),
        payload={"questions": payload_rows},
        schema_name="cissp_translation_batch_review",
        schema=batch_review_schema(),
    )
    expected = {row["question"].id for row in rows}
    reviews = {int(item["question_id"]): item for item in result["reviews"]}
    if set(reviews) != expected:
        raise RuntimeError("Reviewer did not return exactly one result for every question.")
    return reviews, usage


def repair_candidate_from_review(
    client: OpenAI,
    *,
    model: str,
    question: PracticeQuestion,
    candidate: dict,
    review: dict,
) -> tuple[dict, dict[str, int], dict, dict]:
    fields = list(dict.fromkeys(review.get("fields_to_fix") or []))
    if not fields:
        return candidate, empty_usage(), *validate_candidate(question, candidate)
    repaired, usage = call_json(
        client,
        model=model,
        system=(
            "Repair only the fields identified by an independent CISSP translation reviewer. Preserve every "
            "already-correct field, source condition, negation, answer distinction, command, path, standard, law, "
            "acronym, brand, and proper noun. Do not add facts or repair the English source."
        ),
        payload={
            "source": question_source(question),
            "candidate": candidate,
            "review_issues": review.get("issues", []),
            "review_reason": review.get("reason", ""),
            "fields_to_fix": fields,
            "approved_terminology": extract_approved_terminology(
                [str(value) for value in question_source(question).values()]
            ),
        },
        schema_name="cissp_translation_semantic_repair",
        schema=translation_schema(fields),
    )
    updated = dict(candidate)
    updated.update(
        {field: normalize_zh_text(value, field_name=field) for field, value in repaired.items()}
    )
    failures, warnings = validate_candidate(question, updated)
    return updated, usage, failures, warnings


def apply_candidate(
    question: PracticeQuestion,
    candidate: dict,
    *,
    overwrite: bool,
    model: str,
    run_id: int,
) -> None:
    for _, target in FIELDS:
        value = normalize_zh_text(candidate.get(target, ""), field_name=target)
        if value and (overwrite or not clean_text(getattr(question, target, ""))):
            setattr(question, target, value)
    question.translation_status = "ai_reviewed"
    question.translation_model = model
    question.translation_prompt_version = PROMPT_VERSION
    question.termbase_version = termbase_version()
    question.qa_validator_version = QA_VALIDATOR_VERSION
    question.qa_status = "rule_passed"
    question.qa_reasons = "{}"
    question.reviewed_by = "ai_reviewer"
    question.reviewed_at = datetime.utcnow()
    question.translation_run_id = run_id
    question.ai_enriched_at = datetime.utcnow()


def quarantine_source_issue(question: PracticeQuestion, review: dict) -> bool:
    source_status = str(review.get("source_status", "")).strip()
    if source_status not in {"suspect", "unresolvable"}:
        return False

    issues = [str(item).strip() for item in review.get("issues", []) if str(item).strip()]
    reason = clean_text(review.get("reason", ""))
    summary = f"來源審核 {source_status}: {reason or '; '.join(issues)}".strip()
    question.is_disabled = True
    question.needs_review = True
    question.issue_count = max(int(question.issue_count or 0), len(issues) or 1)
    question.issue_summary = summary[:4000]
    question.review_notes = json.dumps(
        {
            "source_status": source_status,
            "issues": issues,
            "reason": reason,
            "review_model": REVIEW_MODEL,
        },
        ensure_ascii=False,
    )
    question.translation_status = "source_review_required"
    question.qa_status = "source_blocked"
    question.qa_reasons = json.dumps({"source_review": issues or [reason]}, ensure_ascii=False)
    return True


def has_missing_required_translation(question: PracticeQuestion) -> bool:
    return any(
        clean_text(getattr(question, source)) and not clean_text(getattr(question, target))
        for source, target in FIELDS
    )
