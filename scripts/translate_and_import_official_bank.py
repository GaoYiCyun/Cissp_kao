"""
Translate CISSP Official Practice Tests (3rd Edition) to Traditional Chinese (zh-TW)
and import them into CisspWeb (both SQLite DB and questions.json).
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from openai import OpenAI

EXTRACTED_FILE = ROOT / "content" / "official_practice_tests_3rd_en.json"
TRANSLATED_FILE = ROOT / "content" / "official_practice_tests_3rd_translated.json"
PROGRESS_FILE = ROOT / "data" / "official_3rd_translation_progress.json"
STATIC_OUTPUT_FILE = ROOT / "questions.json"
DB_PATH = ROOT / "data" / "cissp.db"

SYSTEM_PROMPT = """你是一位通過 CISSP 認證的資安專家與台灣專業資安術語審校員。
請將給定的 CISSP 官方模擬試題（Official Practice Tests 3rd Edition）翻譯為繁體中文（台灣習慣用語，zh-TW）。

翻譯原則與術語規範：
1. 嚴格採用台灣標準資安術語：
   - BCP: 營運持續計畫
   - DRP: 災難復原計畫
   - Access Control: 存取控制
   - Authentication: 身分驗證
   - Authorization: 授權
   - Accounting / Accountability: 責任追查 / 帳號稽核
   - Confidentiality / Integrity / Availability: 機密性 / 完整性 / 可用性
   - Non-repudiation: 不可否認性
   - Due Care: 應盡關注
   - Due Diligence: 應盡職責
   - Least Privilege: 最小權限原則
   - Need-to-know: 知其所需原則
   - Data Custodian: 資料保管員
   - Data Owner: 資料擁有者
   - Single Sign-On: 單一簽入 (SSO)
   - Zero Trust: 零信任
   - Vulnerability / Threat / Exploit: 弱點 / 威脅 / 攻擊利用
2. 常見技術與法規英文縮寫請在中文旁邊附註或保留英文（如：CIA、NIST、GDPR、PCI DSS、HIPAA、SOX、AES、RSA、IAM、KDC、TGT、CASB、SIEM、SOAR 等）。
3. 選項 A、B、C、D 的標籤文字（a_zh, b_zh, c_zh, d_zh）請維持純內容，不要包含 'A.' 或 'B.' 前綴。
4. 解析（exp_zh）請完整翻譯，說明正確選項的依據及其他選項為何錯誤。
5. 輸出請維持為 JSON 格式，包含一個 "items" 陣列，每個元素對應一題的翻譯結果，包含：
   - id: 題目識別碼（維持原樣）
   - q_zh: 題幹中文
   - a_zh: 選項 A 中文
   - b_zh: 選項 B 中文
   - c_zh: 選項 C 中文
   - d_zh: 選項 D 中文
   - exp_zh: 解析中文
"""

def load_extracted_questions() -> list[dict]:
    if not EXTRACTED_FILE.exists():
        raise FileNotFoundError(f"Missing {EXTRACTED_FILE}. Run extract_official_practice_tests.py first.")
    return json.loads(EXTRACTED_FILE.read_text(encoding="utf-8"))

def load_existing_translations() -> dict[int, dict]:
    if not TRANSLATED_FILE.exists():
        return {}
    items = json.loads(TRANSLATED_FILE.read_text(encoding="utf-8"))
    return {item["id"]: item for item in items}

def save_translations(translations: dict[int, dict]):
    sorted_items = [translations[k] for k in sorted(translations.keys())]
    TRANSLATED_FILE.parent.mkdir(parents=True, exist_ok=True)
    TRANSLATED_FILE.write_text(json.dumps(sorted_items, ensure_ascii=False, indent=2), encoding="utf-8")

def translate_batch(client: OpenAI, batch: list[dict], model: str) -> list[dict]:
    payload = []
    for q in batch:
        payload.append({
            "id": q["id"],
            "q_en": q["q_en"],
            "a_en": q["a_en"],
            "b_en": q["b_en"],
            "c_en": q["c_en"],
            "d_en": q["d_en"],
            "ans": q["ans"],
            "exp_en": q["exp_en"],
        })
    
    prompt = f"請翻譯以下 {len(payload)} 道題目為台灣繁體中文：\n" + json.dumps(payload, ensure_ascii=False, indent=2)
    
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    
    content = resp.choices[0].message.content
    data = json.loads(content)
    items = data.get("items", [])
    if not items and isinstance(data, list):
        items = data
    return items

from scripts.update_all_stores import update_all_stores

def update_web_question_bank(translations: dict[int, dict], all_source_qs: list[dict]):
    """
    Compile translated and authentic questions into questions.json, bank-manifest.json, and cissp.db.
    """
    print("\nUpdating all stores (questions.json, bank-manifest.json, cissp.db)...")
    update_all_stores()

def main():
    parser = argparse.ArgumentParser(description="Translate and import CISSP Official 3rd Edition Practice Tests")
    parser.add_argument("--chapter", type=int, help="Translate only specific chapter (1-12)")
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of questions to translate in this run")
    parser.add_argument("--batch-size", type=int, default=5, help="Number of questions per OpenAI API call")
    parser.add_argument("--model", type=str, default="gpt-4o-mini", help="OpenAI Model name")
    parser.add_argument("--update-web", action="store_true", help="Compile and write to questions.json")
    args = parser.parse_args()

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable is not set.")
        sys.exit(1)

    client = OpenAI(api_key=api_key)
    all_qs = load_extracted_questions()
    print(f"Loaded {len(all_qs)} total extracted questions.")

    translations = load_existing_translations()
    print(f"Found {len(translations)} existing translated questions.")

    # Filter target questions
    target_qs = []
    for q in all_qs:
        if args.chapter and q["chapter"] != args.chapter:
            continue
        if q["id"] not in translations:
            target_qs.append(q)

    print(f"Remaining questions to translate for target criteria: {len(target_qs)}")
    if args.limit:
        target_qs = target_qs[:args.limit]
        print(f"Processing up to {len(target_qs)} questions in this batch...")

    if target_qs:
        batch_size = args.batch_size
        total_batches = (len(target_qs) + batch_size - 1) // batch_size
        
        for b_idx in range(total_batches):
            batch = target_qs[b_idx * batch_size : (b_idx + 1) * batch_size]
            q_ids = [q["id"] for q in batch]
            print(f"Translating Batch {b_idx + 1}/{total_batches} (IDs: {q_ids})...", end="", flush=True)
            
            try:
                t0 = time.time()
                translated_items = translate_batch(client, batch, args.model)
                dt = time.time() - t0
                
                # Merge into translations
                matched = 0
                for item in translated_items:
                    item_id = item.get("id")
                    if item_id:
                        translations[item_id] = item
                        matched += 1
                        
                save_translations(translations)
                print(f" Done ({matched}/{len(batch)} translated in {dt:.1f}s)")
            except Exception as e:
                print(f" FAILED: {e}")
                time.sleep(2)

    # Always update web questions if requested or by default
    update_web_question_bank(translations, all_qs)

if __name__ == "__main__":
    main()
