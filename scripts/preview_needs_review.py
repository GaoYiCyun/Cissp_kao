"""
試翻 2 道 needs_review 代表題，顯示前後對比。
"""
from __future__ import annotations
import io, json, os, sys, time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv()

from openai import OpenAI
from app.db import get_session, init_db
from app.models import PracticeQuestion
from app.translation import extract_approved_terminology, normalize_zh_text
from scripts.translate_pdf_question_bank import FIELDS, _FEW_SHOT_EXAMPLES, build_schema

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"

# 代表性題目
TARGET_IDS = [65, 182]

def call_model(client, *, model, question):
    from app.translation import clean_text
    source_texts = [clean_text(getattr(question, s)) for s, _ in FIELDS if clean_text(getattr(question, s))]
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
        "11. For prompt_zh and option_*_zh: output must be almost entirely Traditional Chinese. Only keep English if the term is an approved acronym or official proper noun.\n"
        "12. Remove book citations, page references, and author names from explanation_zh.\n"
        "13. If any option translation looks identical to the English source (not translated), you MUST translate it into Traditional Chinese. Only exception: single acronyms (AES, RSA, KDC) or proper nouns that have no Chinese equivalent.\n"
        "14. For options containing mathematical formulas (e.g. SLE x ARO, AV x EF), keep the formula as-is and add a brief Chinese label in parentheses explaining each variable — do NOT leave the option in English only.\n"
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
        "text": {"format": {"type": "json_schema", "name": "practice_question_translation",
                             "schema": build_schema(), "strict": True}},
    }
    if model.startswith("gpt-5.6"):
        request_options["reasoning"] = {"effort": "none"}

    response = client.responses.create(**request_options)
    usage = {}
    if hasattr(response, "usage") and response.usage:
        u = response.usage
        usage = {"input_tokens": getattr(u, "input_tokens", 0),
                 "output_tokens": getattr(u, "output_tokens", 0)}
    return json.loads(response.output_text), usage


def show_comparison(label, old, new):
    old = (old or "").strip()
    new = (new or "").strip()
    changed = "← 已更新 ✓" if old != new else "（未變動）"
    print(f"  {label}:")
    print(f"    舊: {old[:180]}")
    print(f"    新: {new[:180]}  {changed}")


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("缺少 OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-5.6-luna")
    print(f"模型: {model}\n")

    client = OpenAI(api_key=api_key)
    init_db(DATABASE_URL)
    db = get_session()

    try:
        for qid in TARGET_IDS:
            q = db.query(PracticeQuestion).filter_by(id=qid).one_or_none()
            if not q:
                print(f"[跳過] ID={qid} 找不到")
                continue

            print("=" * 72)
            print(f"ID={q.id} | Q#{q.question_number}")
            print(f"issue_summary: {q.issue_summary}")
            print(f"needs_review : {q.needs_review}")
            print()
            print(f"【英文題目】")
            print(f"  {q.prompt}")
            print(f"  A) {q.option_a}")
            print(f"  B) {q.option_b}")
            print(f"  C) {q.option_c}")
            print(f"  D) {q.option_d}")
            print(f"  Answer: {q.answer_key}")
            if q.explanation:
                print(f"  Explanation: {q.explanation[:200]}")

            print()
            print("【翻譯中...】")
            try:
                result, usage = call_model(client, model=model, question=q)
                norm = {t: normalize_zh_text(result.get(t, ""), field_name=t) for _, t in FIELDS}

                print(f"  Token: input={usage.get('input_tokens',0):,}  output={usage.get('output_tokens',0):,}")
                print()
                print("【前後對比】")
                show_comparison("題目", q.prompt_zh, norm.get("prompt_zh"))
                for opt in ["a", "b", "c", "d"]:
                    show_comparison(f"選項{opt.upper()}", getattr(q, f"option_{opt}_zh"), norm.get(f"option_{opt}_zh"))
                show_comparison("解說", q.explanation_zh, norm.get("explanation_zh"))

            except Exception as exc:
                print(f"  ✗ 失敗: {exc}")

            print()
            time.sleep(1)

    finally:
        db.close()


if __name__ == "__main__":
    main()
