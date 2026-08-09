from __future__ import annotations

import json
import re
from hashlib import sha256
from functools import lru_cache
from pathlib import Path

TERMBASE_PATH = Path(__file__).with_name("translation_termbase.json")
TERMBASE_MODES = {"translate", "preserve", "bilingual", "contextual", "command"}
QA_VALIDATOR_VERSION = "2026-07-20.3"
ENGLISH_WORD_RE = re.compile(r"[A-Za-z]{4,}")
ASCII_LONG_RE = re.compile(r"[A-Za-z][A-Za-z0-9/().,:;_+-]{8,}")
TECHNICAL_LITERAL_RE = re.compile(r"^(?:[A-Za-z0-9._+-]*[\\/])+(?:[A-Za-z0-9._+-]+)$")
PARENTHETICAL_ENGLISH_RE = re.compile(r"[（(]\s*([A-Za-z][A-Za-z0-9 /&+.,;:_-]{2,})\s*[)）]")
REFERENCE_TAIL_RE = re.compile(r"\s*(?:[—-]\s*)?(?:[（(]\s*)?(?:參考|出處)[:：].*$")
SIMPLIFIED_ONLY_CHARS = set(
    "为这证网络计统术务风险权责审议应关国门开后备据处条项协录认级综线与书会发"
)
MOJIBAKE_MARKERS = (
    "隞",
    "蝮",
    "摰",
    "銝",
    "頨",
    "霅",
    "撖",
    "閮",
    "敹",
    "憿",
    "蝔",
    "蝬",
    "瘥",
    "餈",
    "璅",
    "靽",
    "雿",
)


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def is_translatable(text: str) -> bool:
    normalized = clean_text(text)
    if not normalized:
        return False
    if contains_cjk(normalized):
        return False
    return any(char.isalpha() for char in normalized)


def english_word_count(text: str) -> int:
    return len(ENGLISH_WORD_RE.findall(text))


def long_ascii_fragment_count(text: str) -> int:
    return len(ASCII_LONG_RE.findall(text))


def contains_simplified_chars(text: str) -> bool:
    return any(char in SIMPLIFIED_ONLY_CHARS for char in text)


def contains_mojibake(text: str) -> bool:
    return any(marker in text for marker in MOJIBAKE_MARKERS)


def normalize_translation(text: str, source_text: str = "") -> str:
    normalized = clean_text(text)
    approved = lookup_approved_term(source_text)
    if approved:
        return approved["zh_tw"]
    return normalized


def termbase_entry_mode(item: dict) -> str:
    mode = clean_text(item.get("mode", "")).lower()
    if mode in TERMBASE_MODES:
        return mode
    return "preserve" if item.get("keep_english", False) else "translate"


def termbase_version() -> str:
    return sha256(TERMBASE_PATH.read_bytes()).hexdigest()[:12]


@lru_cache(maxsize=1)
def load_keep_english_terms() -> tuple[str, ...]:
    terms: set[str] = set()
    for item in load_approved_termbase():
        if termbase_entry_mode(item) not in {"preserve", "bilingual", "command"}:
            continue
        terms.add(clean_text(item["en"]))
        for alias in item.get("aliases", []):
            terms.add(clean_text(alias))
    return tuple(sorted((term for term in terms if term), key=len, reverse=True))


@lru_cache(maxsize=1)
def load_known_english_terms() -> tuple[str, ...]:
    terms: set[str] = set()
    for item in load_approved_termbase():
        terms.add(clean_text(item["en"]))
        terms.update(clean_text(alias) for alias in item.get("aliases", []))
    return tuple(sorted((term for term in terms if term), key=len, reverse=True))


@lru_cache(maxsize=1)
def load_replaceable_terms() -> tuple[tuple[str, str], ...]:
    entries: list[tuple[str, str]] = []
    for item in load_approved_termbase():
        if termbase_entry_mode(item) != "translate":
            continue
        zh_tw = clean_text(item["zh_tw"])
        if not zh_tw:
            continue
        entries.append((clean_text(item["en"]), zh_tw))
        for alias in item.get("aliases", []):
            entries.append((clean_text(alias), zh_tw))
    deduped: dict[str, str] = {}
    for source, target in sorted(entries, key=lambda item: len(item[0]), reverse=True):
        if source and source.casefold() not in deduped:
            deduped[source.casefold()] = target
    return tuple((source, target) for source, target in sorted(((key, value) for key, value in deduped.items()), key=lambda item: len(item[0]), reverse=True))


def load_json_cache(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    raw_cache = json.loads(path.read_text(encoding="utf-8"))
    return {
        clean_text(key): normalize_translation(value, key)
        for key, value in raw_cache.items()
        if clean_text(key)
    }


def save_json_cache(path: Path, cache: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = dict(sorted(((key, value) for key, value in cache.items() if key and value), key=lambda item: item[0]))
    path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")


@lru_cache(maxsize=1)
def load_approved_termbase() -> list[dict]:
    payload = json.loads(TERMBASE_PATH.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("translation_termbase.json must contain a JSON array")

    seen: set[str] = set()
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ValueError(f"Termbase entry {index} must be an object")
        english = clean_text(item.get("en", ""))
        if not english or not clean_text(item.get("zh_tw", "")):
            raise ValueError(f"Termbase entry {index} requires en and zh_tw")
        key = english.casefold()
        if key in seen:
            raise ValueError(f"Duplicate termbase entry: {english}")
        seen.add(key)
        mode = clean_text(item.get("mode", "")).lower()
        if mode and mode not in TERMBASE_MODES:
            raise ValueError(f"Unsupported termbase mode for {english}: {mode}")
    return payload


def lookup_approved_term(text: str) -> dict | None:
    normalized = clean_text(text).casefold()
    if not normalized:
        return None

    for item in load_approved_termbase():
        terms = [item["en"], *item.get("aliases", [])]
        if any(normalized == clean_text(term).casefold() for term in terms):
            return item
    return None


def should_preserve_literal(text: str) -> bool:
    normalized = clean_text(text)
    if not normalized:
        return False
    approved = lookup_approved_term(normalized)
    if approved and termbase_entry_mode(approved) in {"preserve", "bilingual", "command"}:
        return True
    if normalized.isupper() and len(normalized) <= 12 and " " not in normalized:
        return True
    if TECHNICAL_LITERAL_RE.fullmatch(normalized):
        return True
    return False


def _term_matches(text: str, term: str) -> bool:
    escaped = re.escape(term.casefold())
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text.casefold()) is not None


def _replace_term(text: str, source_term: str, target_term: str) -> str:
    escaped = re.escape(source_term)
    pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
    return re.sub(pattern, target_term, text, flags=re.IGNORECASE)


def extract_approved_terminology(texts: list[str], *, max_terms: int = 24) -> list[dict]:
    combined = "\n".join(clean_text(text) for text in texts if clean_text(text))
    if not combined:
        return []

    matches: list[dict] = []
    seen: set[str] = set()
    for item in load_approved_termbase():
        candidates = [item["en"], *item.get("aliases", [])]
        if not any(_term_matches(combined, candidate) for candidate in candidates):
            continue
        key = item["en"].casefold()
        if key in seen:
            continue
        seen.add(key)
        matches.append(
            {
                "en": item["en"],
                "zh_tw": item["zh_tw"],
                "mode": termbase_entry_mode(item),
                "category": item.get("category", "general"),
                "keep_english": termbase_entry_mode(item) in {"preserve", "bilingual", "command"},
                "notes": item.get("notes", ""),
            }
        )
        if len(matches) >= max_terms:
            break
    return matches


def replace_embedded_terms(text: str) -> str:
    normalized = clean_text(text)
    if not normalized:
        return normalized
    updated = normalized
    for source_term, target_term in load_replaceable_terms():
        updated = _replace_term(updated, source_term, target_term)
    return clean_text(updated)


def strip_reference_tail(text: str) -> str:
    normalized = clean_text(text)
    if not normalized:
        return normalized
    return clean_text(REFERENCE_TAIL_RE.sub("", normalized))


def is_allowed_english_fragment(fragment: str) -> bool:
    normalized = clean_text(fragment)
    if not normalized:
        return True
    if normalized.isupper() and len(normalized) <= 12:
        return True
    return any(_term_matches(normalized, term) for term in load_keep_english_terms())


def find_unapproved_english_parentheses(text: str) -> tuple[str, ...]:
    normalized = clean_text(text)
    if not normalized:
        return ()
    return tuple(
        fragment
        for fragment in (clean_text(match.group(1)) for match in PARENTHETICAL_ENGLISH_RE.finditer(normalized))
        if fragment and not is_allowed_english_fragment(fragment)
    )


def strip_unapproved_english_parentheses(text: str) -> str:
    """Backward-compatible no-op: unknown terminology must never be deleted."""
    return clean_text(text)


def strip_allowed_english_fragments(text: str) -> str:
    updated = clean_text(text)
    if not updated:
        return updated
    for term in load_known_english_terms():
        updated = _replace_term(updated, term, "")
    updated = re.sub(r"\b[A-Z]{2,12}\b", "", updated)
    return clean_text(updated)


def normalize_zh_text(text: str, *, field_name: str) -> str:
    normalized = clean_text(text)
    if not normalized:
        return normalized
    if field_name == "explanation_zh":
        normalized = strip_reference_tail(normalized)
    normalized = clean_text(normalized.replace("（ ）", "").replace("()", ""))
    return normalized


def validate_translation(
    *,
    source_text: str,
    translated_text: str,
    field_name: str,
    allow_same_as_source: bool = False,
    max_english_words: int = 10,
    max_long_ascii_fragments: int = 2,
) -> list[str]:
    issues: list[str] = []
    source = clean_text(source_text)
    target = normalize_zh_text(translated_text, field_name=field_name)

    if not source:
        return issues
    if not target:
        return [f"{field_name}:missing_translation"]
    if contains_mojibake(target):
        issues.append(f"{field_name}:contains_mojibake")
    if contains_simplified_chars(target):
        issues.append(f"{field_name}:contains_simplified_chars")

    looks_like_acronym = source.isupper() and len(source) <= 10 and " " not in source
    allow_same_as_source = allow_same_as_source or should_preserve_literal(source)
    if source == target and not allow_same_as_source and not looks_like_acronym:
        issues.append(f"{field_name}:same_as_source")

    # Bilingual parentheticals are reviewed separately; they must not be deleted
    # from stored text or counted as ordinary untranslated prose.
    return issues


def translation_review_warnings(
    *,
    translated_text: str,
    field_name: str,
    max_english_words: int = 10,
    max_long_ascii_fragments: int = 2,
) -> list[str]:
    target = clean_text(translated_text)
    issues: list[str] = []
    if find_unapproved_english_parentheses(target):
        issues.append(f"{field_name}:unknown_english_parenthetical")
    english_checked = clean_text(PARENTHETICAL_ENGLISH_RE.sub("", target))
    english_checked = strip_allowed_english_fragments(english_checked)
    if contains_cjk(target) and english_word_count(english_checked) > max_english_words:
        issues.append(f"{field_name}:review_english_ratio")
    elif contains_cjk(target) and long_ascii_fragment_count(english_checked) >= max_long_ascii_fragments:
        issues.append(f"{field_name}:review_ascii_fragments")
    return issues


def validate_question_translation(source_fields: dict[str, str], translated_fields: dict[str, str]) -> dict[str, list[str]]:
    failures: dict[str, list[str]] = {}
    field_thresholds = {
        "prompt_zh": (8, 2),
        "option_a_zh": (6, 1),
        "option_b_zh": (6, 1),
        "option_c_zh": (6, 1),
        "option_d_zh": (6, 1),
        "explanation_zh": (10, 2),
    }
    for field_name, source_text in source_fields.items():
        max_english_words, max_long_ascii_fragments = field_thresholds.get(field_name, (10, 2))
        issues = validate_translation(
            source_text=source_text,
            translated_text=translated_fields.get(field_name, ""),
            field_name=field_name,
            max_english_words=max_english_words,
            max_long_ascii_fragments=max_long_ascii_fragments,
        )
        if issues:
            failures[field_name] = issues
    return failures


def validate_question_translation_warnings(translated_fields: dict[str, str]) -> dict[str, list[str]]:
    warnings: dict[str, list[str]] = {}
    field_thresholds = {
        "prompt_zh": (8, 2),
        "option_a_zh": (6, 1),
        "option_b_zh": (6, 1),
        "option_c_zh": (6, 1),
        "option_d_zh": (6, 1),
        "option_e_zh": (6, 1),
        "option_f_zh": (6, 1),
        "explanation_zh": (10, 2),
    }
    for field_name, translated_text in translated_fields.items():
        max_english_words, max_long_ascii_fragments = field_thresholds.get(field_name, (10, 2))
        issues = translation_review_warnings(
            translated_text=translated_text,
            field_name=field_name,
            max_english_words=max_english_words,
            max_long_ascii_fragments=max_long_ascii_fragments,
        )
        if issues:
            warnings[field_name] = issues
    return warnings


# ── Semantic QA (second-pass AI reviewer) ────────────────────────────────────

_SEMANTIC_QA_SYSTEM_PROMPT = (
    "You are a strict CISSP Traditional Chinese translation QA reviewer. "
    "Given a source English field and its Traditional Chinese translation, "
    "identify whether any of the following problems exist:\n"
    "1. over_translation: The translation adds facts, reasoning, or context NOT present in the source.\n"
    "2. meaning_drift: The core meaning of the source has been altered or lost.\n"
    "3. term_errors: Any CISSP technical term is mistranslated (e.g. wrong zh-TW equivalent).\n"
    "4. simplified_chars: Simplified Chinese characters are used instead of Traditional Chinese.\n"
    "5. slash_ambiguity: Slash-notation (A/B) is used where a single term should appear.\n"
    "Be conservative: only flag genuine problems, not stylistic differences. "
    "Return ONLY a JSON object with this exact schema: "
    "{\"pass\": bool, \"over_translation\": bool, \"meaning_drift\": bool, "
    "\"term_errors\": [\"list of wrong term strings\"], "
    "\"simplified_chars\": bool, \"slash_ambiguity\": bool, \"notes\": \"brief explanation\"}"
)


def semantic_qa_pass(
    client: "openai.OpenAI",  # type: ignore[name-defined]
    *,
    model: str = "gpt-5.6-luna",
    source_fields: dict[str, str],
    translated_fields: dict[str, str],
) -> dict[str, dict]:
    """Run an AI-powered semantic QA check on translated fields.

    Returns a dict keyed by field name. Each value is the QA result JSON
    (keys: pass, over_translation, meaning_drift, term_errors,
    simplified_chars, slash_ambiguity, notes).

    Only fields where source is non-empty AND translation is non-empty are checked.

    Usage example::

        from app.translation import semantic_qa_pass
        from openai import OpenAI

        client = OpenAI()
        results = semantic_qa_pass(
            client,
            model="gpt-5.6-luna",
            source_fields={"prompt_zh": "Which of the following...", ...},
            translated_fields={"prompt_zh": "下列何者...", ...},
        )
        for field, qa in results.items():
            if not qa["pass"]:
                print(f"FAIL {field}: {qa['notes']}")
    """
    import json as _json

    results: dict[str, dict] = {}
    for field_name, source_text in source_fields.items():
        source = clean_text(source_text)
        translated = clean_text(translated_fields.get(field_name, ""))
        if not source or not translated:
            continue

        user_content = _json.dumps(
            {"field": field_name, "source": source, "translation": translated},
            ensure_ascii=False,
        )
        try:
            response = client.responses.create(
                model=model,
                input=[
                    {"role": "system", "content": _SEMANTIC_QA_SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "semantic_qa_result",
                        "strict": True,
                        "schema": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "pass": {"type": "boolean"},
                                "over_translation": {"type": "boolean"},
                                "meaning_drift": {"type": "boolean"},
                                "term_errors": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "simplified_chars": {"type": "boolean"},
                                "slash_ambiguity": {"type": "boolean"},
                                "notes": {"type": "string"},
                            },
                            "required": [
                                "pass",
                                "over_translation",
                                "meaning_drift",
                                "term_errors",
                                "simplified_chars",
                                "slash_ambiguity",
                                "notes",
                            ],
                        },
                    }
                },
            )
            results[field_name] = _json.loads(response.output_text)
        except Exception as exc:  # pragma: no cover
            results[field_name] = {
                "pass": False,
                "over_translation": False,
                "meaning_drift": False,
                "term_errors": [],
                "simplified_chars": False,
                "slash_ambiguity": False,
                "notes": f"qa_error: {exc}",
            }
    return results

