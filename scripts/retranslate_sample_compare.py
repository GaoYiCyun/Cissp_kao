"""
比較翻譯品質腳本：重新翻譯審核中的 5 道題目，追蹤 token 用量與費用。
使用新的 gpt-5.6-luna + 強化 prompt + 擴充 termbase。
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from app.db import get_session, init_db
from app.models import PracticeQuestion
from app.translation import extract_approved_terminology, normalize_zh_text
from scripts.translate_pdf_question_bank import (
    FIELDS,
    _FEW_SHOT_EXAMPLES,
    build_schema,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"

# 審核時抽到的 5 道題目 ID
TARGET_IDS = [696, 462, 1569, 997, 1646]

# gpt-5.6-luna 定價（per 1M tokens，USD）
# 若不確定可修改這裡
MODEL_PRICING = {
    "gpt-5.6-luna": {"input_usd": 3.00, "output_usd": 15.00},
    "gpt-5-mini":   {"input_usd": 0.25, "output_usd": 2.00},
    "gpt-5":        {"input_usd": 1.25, "output_usd": 10.00},
}


def call_model_with_usage(client: OpenAI, *, model: str, question: PracticeQuestion) -> tuple[dict, dict]:
    """Call translation model; return (result_dict, usage_dict)."""
    from app.translation import clean_text

    source_texts = [
        clean_text(getattr(question, src))
        for src, _ in FIELDS
        if clean_text(getattr(question, src))
    ]
    terminology = extract_approved_terminology(source_texts)

    system_prompt = (
        "You are a strict Traditional Chinese (zh-TW, Taiwan standard) translator for CISSP multiple-choice exam questions. "
        "Your ONLY job is to faithfully translate — not interpret, not teach, not expand. "
        "Follow ALL of the rules below without exception:\n"
        "1. TRANSLATE ONLY WHAT IS WRITTEN. Do NOT add facts, explanations, analogies, or context not present in the source.\n"
        "2. Use approved_terminology zh_tw values EXACTLY when a term matches — no synonyms, no paraphrasing.\n"
        "3. For explanation_zh: translate the sentence meaning only. Never expand on the concept or append extra reasoning.\n"
        "4. Do NOT use slash-notation (A/B) to express uncertainty. Choose ONE best translation per term.\n"
        "5. 'noise' in electrical/power context → 電力雜訊. In general signal context → 雜訊.\n"
        "6. 'revert' → 還原. 'rollback' → 回滾. These are different and must not be used interchangeably.\n"
        "7. 'authentication certificate' → 身分驗證憑證. Never '身份別機制' or any slash variant.\n"
        "8. 'executive' in CISSP governance/org context → 高階主管. Never '執行'.\n"
        "9. 'audit' → 稽核. 'audit/revert' → 稽核與還原.\n"
        "10. Preserve approved acronyms (MitM, DoS, IaC, BCP, SDLC, UPS, etc.) exactly as shown in approved_terminology.\n"
        "11. For prompt_zh and option_*_zh: output must be almost entirely Traditional Chinese.\n"
        "12. Remove book citations, page references, and author names from explanation_zh.\n"
        "Return only valid JSON matching the schema."
    )

    user_payload = {
        "task": "translate_question_fields_only",
        "few_shot_examples": _FEW_SHOT_EXAMPLES,
        "source": {
            "prompt": question.prompt,
            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,
            "explanation": question.explanation,
        },
        "approved_terminology": terminology,
    }

    request_options = {
        "model": model,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "practice_question_translation",
                "schema": build_schema(),
                "strict": True,
            }
        },
    }
    if model.startswith("gpt-5.6"):
        request_options["reasoning"] = {"effort": "none"}

    response = client.responses.create(**request_options)

    # 取出 usage
    usage = {}
    if hasattr(response, "usage") and response.usage:
        u = response.usage
        usage = {
            "input_tokens": getattr(u, "input_tokens", 0),
            "output_tokens": getattr(u, "output_tokens", 0),
            "total_tokens": getattr(u, "total_tokens", 0),
        }

    return json.loads(response.output_text), usage


def calc_cost(usage: dict, model: str) -> float:
    pricing = MODEL_PRICING.get(model)
    if not pricing:
        # 猜測定價
        pricing = {"input_usd": 3.00, "output_usd": 15.00}
    input_cost = (usage.get("input_tokens", 0) / 1_000_000) * pricing["input_usd"]
    output_cost = (usage.get("output_tokens", 0) / 1_000_000) * pricing["output_usd"]
    return input_cost + output_cost


def diff_line(label: str, old: str, new: str) -> str:
    old = (old or "").strip()
    new = (new or "").strip()
    changed = " ← 已更新" if old != new else " （未變動）"
    lines = [f"  {label}:"]
    lines.append(f"    舊: {old[:150]}")
    lines.append(f"    新: {new[:150]}{changed}")
    return "\n".join(lines)


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("缺少 OPENAI_API_KEY，請在 .env 設定。")

    model = os.getenv("OPENAI_MODEL", "gpt-5.6-luna")
    print(f"使用模型: {model}")
    print(f"目標題目 IDs: {TARGET_IDS}")
    print("=" * 80)

    client = OpenAI(api_key=api_key)
    init_db(DATABASE_URL)
    db = get_session()

    total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    total_cost_usd = 0.0
    updated_fields_count = 0
    question_results = []

    try:
        for qid in TARGET_IDS:
            question = db.query(PracticeQuestion).filter_by(id=qid).one_or_none()
            if question is None:
                print(f"\n[跳過] ID={qid} 找不到")
                continue

            print(f"\n{'='*80}")
            print(f"翻譯中... ID={qid} | Q#{question.question_number}")
            print(f"英文題目: {question.prompt[:120]}...")

            try:
                result, usage = call_model_with_usage(client, model=model, question=question)

                # 正規化結果
                normalized = {
                    target: normalize_zh_text(result.get(target, ""), field_name=target)
                    for _, target in FIELDS
                }

                # 計算費用
                cost = calc_cost(usage, model)
                total_cost_usd += cost
                for k in total_usage:
                    total_usage[k] += usage.get(k, 0)

                print(f"\n  Token 用量: input={usage.get('input_tokens',0):,}  output={usage.get('output_tokens',0):,}  total={usage.get('total_tokens',0):,}")
                print(f"  費用估算: ${cost:.6f} USD")

                # 比對每個欄位
                changed = 0
                print("\n  --- 翻譯對比 ---")

                old_prompt = (question.prompt_zh or "").strip()
                new_prompt = normalized.get("prompt_zh", "").strip()
                print(diff_line("題目", old_prompt, new_prompt))
                if old_prompt != new_prompt:
                    changed += 1

                for opt in ["a", "b", "c", "d"]:
                    field = f"option_{opt}_zh"
                    old_v = (getattr(question, field) or "").strip()
                    new_v = normalized.get(field, "").strip()
                    print(diff_line(f"選項{opt.upper()}", old_v, new_v))
                    if old_v != new_v:
                        changed += 1

                old_exp = (question.explanation_zh or "").strip()
                new_exp = normalized.get("explanation_zh", "").strip()
                print(diff_line("解說", old_exp[:200], new_exp[:200]))
                if old_exp != new_exp:
                    changed += 1

                updated_fields_count += changed
                question_results.append({
                    "id": qid,
                    "q_num": question.question_number,
                    "changed_fields": changed,
                    "usage": usage,
                    "cost_usd": cost,
                    "new_translation": normalized,
                })
                print(f"\n  ✓ 共 {changed}/6 個欄位有變動")

                time.sleep(0.5)

            except Exception as exc:
                print(f"  ✗ 翻譯失敗: {exc}")

    finally:
        db.close()

    # 總結
    print(f"\n{'='*80}")
    print("📊 Token 用量與費用總結")
    print("=" * 80)
    pricing = MODEL_PRICING.get(model, {"input_usd": 3.00, "output_usd": 15.00})
    print(f"模型: {model}")
    print(f"定價基準: ${pricing['input_usd']}/M input tokens, ${pricing['output_usd']}/M output tokens")
    print(f"(若 gpt-5.6-luna 實際定價不同，請在腳本頂部 MODEL_PRICING 修改)\n")

    print(f"{'題目':>8} {'輸入Token':>12} {'輸出Token':>12} {'總Token':>10} {'費用(USD)':>12} {'更動欄位':>8}")
    print("-" * 70)
    for r in question_results:
        u = r["usage"]
        print(f"ID={r['id']:>4} {u.get('input_tokens',0):>12,} {u.get('output_tokens',0):>12,} {u.get('total_tokens',0):>10,} ${r['cost_usd']:>11.6f} {r['changed_fields']:>6}/6")

    print("-" * 70)
    print(f"{'合計':>8} {total_usage['input_tokens']:>12,} {total_usage['output_tokens']:>12,} {total_usage['total_tokens']:>10,} ${total_cost_usd:>11.6f}")
    print(f"\n全部 5 題合計費用：${total_cost_usd:.4f} USD (≈ NT${total_cost_usd * 32:.2f})")

    # 推估全量費用
    if len(question_results) > 0:
        avg_cost = total_cost_usd / len(question_results)
        total_questions = 1819
        estimated_total = avg_cost * total_questions
        print(f"\n📌 全量 {total_questions} 題推估費用：${estimated_total:.2f} USD (≈ NT${estimated_total * 32:.0f})")
        avg_tokens = total_usage["total_tokens"] / len(question_results)
        print(f"   平均每題 {avg_tokens:,.0f} tokens")


if __name__ == "__main__":
    main()
