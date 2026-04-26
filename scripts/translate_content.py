from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import Term

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
CACHE_PATH = ROOT / "data" / "translation_cache_zh_tw.json"
TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
DELIMITER = "\n|||000ZXQZXQ000|||\n"
FIELDS = [
    ("term", "term_zh"),
    ("acronym_expansion", "acronym_expansion_zh"),
    ("definition", "definition_zh"),
    ("extended_definition", "extended_definition_zh"),
    ("synonyms", "synonyms_zh"),
    ("related_terms", "related_terms_zh"),
]
EXACT_OVERRIDES = {
    "access control": "存取控制",
    "accountability": "可歸責性",
    "authentication": "身分驗證",
    "authorization": "授權",
    "availability": "可用性",
    "confidentiality": "機密性",
    "data integrity": "資料完整性",
    "defense in depth": "縱深防禦",
    "hash function": "雜湊函式",
    "identity": "身分",
    "integrity": "完整性",
    "least privilege": "最小權限",
    "mandatory access control": "強制存取控制",
    "multi-factor authentication": "多因子驗證",
    "non-repudiation": "不可否認性",
    "role based access control": "角色型存取控制",
    "risk management": "風險管理",
    "security architecture": "安全架構",
    "security kernel": "安全核心",
    "separation of duties": "職務分離",
    "single sign-on": "單一登入",
    "+": "加法",
}
STYLE_REPLACEMENTS = {
    "整数": "整數",
    "二进制": "二進位",
    "字节": "位元組",
    "位串": "位元串",
    "比特": "位元",
    "数据": "資料",
    "数据库": "資料庫",
    "用户": "使用者",
    "网络": "網路",
    "应用程序": "應用程式",
    "软件": "軟體",
    "硬件": "硬體",
    "缓存": "快取",
    "凭证": "認證資料",
    "证书": "憑證",
    "证据": "證據",
    "证实": "證實",
    "密钥": "金鑰",
    "密鑰導出函數": "金鑰衍生函式",
    "接口": "介面",
    "节点": "節點",
    "进程": "程序",
    "长度": "長度",
    "顺序": "順序",
    "函数": "函式",
    "函數": "函式",
    "算法": "演算法",
    "导出": "衍生",
    "输入": "輸入",
    "输出": "輸出",
    "选项": "選項",
    "可选": "可選",
    "恶意": "惡意",
    "攻击": "攻擊",
    "权限": "權限",
    "日志": "日誌",
    "审计": "稽核",
    "审查": "審查",
    "备份": "備份",
    "恢复": "復原",
    "配置": "組態",
    "设备": "裝置",
    "协议": "協定",
    "密碼學": "密碼學",
}


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def is_translatable(text: str) -> bool:
    text = clean_text(text)
    if not text:
        return False
    if contains_cjk(text):
        return False
    return any(char.isalpha() for char in text)


def load_cache() -> dict[str, str]:
    if not CACHE_PATH.exists():
        return {}
    raw_cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {key: normalize_translation(value, key) for key, value in raw_cache.items()}


def save_cache(cache: dict[str, str]) -> None:
    CACHE_PATH.parent.mkdir(exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def translate_batch(texts: list[str], target_lang: str) -> list[str]:
    payload = DELIMITER.join(texts)
    params = {
        "client": "gtx",
        "sl": "en",
        "tl": target_lang,
        "dt": "t",
        "q": payload,
    }

    for attempt in range(3):
        response = requests.get(TRANSLATE_URL, params=params, timeout=60)
        response.raise_for_status()
        data = response.json()
        translated_text = "".join(part[0] for part in data[0] if part[0])
        translated_items = [normalize_translation(item, source) for item, source in zip(translated_text.split(DELIMITER), texts)]
        if len(translated_items) == len(texts):
            return translated_items
        time.sleep(1.5 * (attempt + 1))

    translated_items = []
    for item in texts:
        translated_items.append(translate_one(item, target_lang))
    return translated_items


def translate_one(text: str, target_lang: str) -> str:
    params = {
        "client": "gtx",
        "sl": "en",
        "tl": target_lang,
        "dt": "t",
        "q": text,
    }
    response = requests.get(TRANSLATE_URL, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()
    return normalize_translation("".join(part[0] for part in data[0] if part[0]), text)


def batch_texts(texts: list[str], max_chars: int, max_items: int) -> list[list[str]]:
    batches: list[list[str]] = []
    current_batch: list[str] = []
    current_size = 0

    for text in texts:
        projected = current_size + len(text) + (len(DELIMITER) if current_batch else 0)
        if current_batch and (len(current_batch) >= max_items or projected > max_chars):
            batches.append(current_batch)
            current_batch = []
            current_size = 0

        current_batch.append(text)
        current_size += len(text) + (len(DELIMITER) if len(current_batch) > 1 else 0)

    if current_batch:
        batches.append(current_batch)
    return batches


def normalize_translation(text: str, source_text: str) -> str:
    normalized = clean_text(text)
    exact_override = EXACT_OVERRIDES.get(clean_text(source_text).casefold())
    if exact_override:
        return exact_override

    for source, target in STYLE_REPLACEMENTS.items():
        normalized = normalized.replace(source, target)

    normalized = normalized.replace("存取權控制", "存取控制")
    normalized = normalized.replace("訪問控制", "存取控制")
    normalized = normalized.replace("安全內核", "安全核心")
    normalized = normalized.replace("角色型基礎存取控制", "角色型存取控制")
    normalized = normalized.replace("多因素驗證", "多因子驗證")
    normalized = normalized.replace("單點登入", "單一登入")
    normalized = normalized.replace("身份", "身分")
    normalized = normalized.replace("演演算法", "演算法")
    normalized = normalized.replace("添加。例如", "加法。例如")
    return normalized


def collect_pending_texts(records: list[Term], field_pairs: list[tuple[str, str]], overwrite: bool) -> list[str]:
    pending: set[str] = set()
    for record in records:
        for source_field, target_field in field_pairs:
            source_value = clean_text(getattr(record, source_field))
            target_value = clean_text(getattr(record, target_field))
            if not is_translatable(source_value):
                continue
            if not overwrite and target_value:
                continue
            pending.add(source_value)
    return sorted(pending)


def apply_translations(
    records: list[Term],
    field_pairs: list[tuple[str, str]],
    translations: dict[str, str],
    overwrite: bool,
) -> int:
    updates = 0
    for record in records:
        changed = False
        for source_field, target_field in field_pairs:
            source_value = clean_text(getattr(record, source_field))
            target_value = clean_text(getattr(record, target_field))
            if not is_translatable(source_value):
                continue
            if not overwrite and target_value:
                continue

            translated = translations.get(source_value, "")
            if translated and translated != target_value:
                setattr(record, target_field, translated)
                changed = True
        if changed:
            updates += 1
    return updates


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate imported CISSP content to Traditional Chinese.")
    parser.add_argument("--limit", type=int, default=0, help="Only translate the first N terms for testing.")
    parser.add_argument("--overwrite", action="store_true", help="Re-translate rows that already have Chinese text.")
    parser.add_argument("--apply-cache-only", action="store_true", help="Only write cached translations back to the database.")
    parser.add_argument("--target-lang", default="zh-TW", help="Target language, default: zh-TW.")
    parser.add_argument("--max-batch-chars", type=int, default=3200, help="Max characters per translation request.")
    parser.add_argument("--max-batch-items", type=int, default=12, help="Max texts per translation request.")
    args = parser.parse_args()

    init_db(DATABASE_URL)
    db = get_session()
    try:
        query = db.query(Term).order_by(Term.id.asc())
        if args.limit > 0:
            query = query.limit(args.limit)
        records = query.all()
        if not records:
            print("No terms found.")
            return

        cache = load_cache()
        pending_texts = [text for text in collect_pending_texts(records, FIELDS, args.overwrite) if text not in cache]
        print(f"Terms loaded: {len(records)}")
        print(f"Unique texts pending translation: {len(pending_texts)}")

        if pending_texts and not args.apply_cache_only:
            batches = batch_texts(pending_texts, max_chars=args.max_batch_chars, max_items=args.max_batch_items)
            print(f"Batches to translate: {len(batches)}")
            for index, batch in enumerate(batches, start=1):
                translated_items = translate_batch(batch, target_lang=args.target_lang)
                for source, translated in zip(batch, translated_items):
                    cache[source] = translated

                if index == 1 or index % 20 == 0 or index == len(batches):
                    save_cache(cache)
                    updates = apply_translations(records, FIELDS, cache, args.overwrite)
                    db.commit()
                    print(f"Translated batch {index}/{len(batches)} | rows updated so far: {updates}")
                time.sleep(0.25)

            save_cache(cache)

        updates = apply_translations(records, FIELDS, cache, args.overwrite)
        db.commit()
        print(f"Rows updated: {updates}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
