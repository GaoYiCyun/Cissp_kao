"""
分析 needs_review=1 的 167 道題：
- 看 issue_summary / review_notes 的內容
- 抽樣幾道題的翻譯內容
- 確認這些題目的翻譯問題模式
"""
import json, re, sqlite3, sys, io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "cissp.db"

conn = sqlite3.connect(str(DB_PATH))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 取出所有 needs_review=1 的題目
cur.execute("""
    SELECT id, question_number, bank_id,
           prompt, prompt_zh,
           option_a, option_a_zh,
           option_b, option_b_zh,
           option_c, option_c_zh,
           option_d, option_d_zh,
           answer_key,
           explanation, explanation_zh,
           issue_count, issue_summary, review_notes,
           translation_status, qa_status
    FROM practice_questions
    WHERE needs_review = 1
    ORDER BY id
""")
rows = [dict(r) for r in cur.fetchall()]
print(f"needs_review=1 總計：{len(rows)} 題\n")

# ── 1. issue_summary 分布 ─────────────────────────────────────────────────────
from collections import Counter
summaries = Counter()
for r in rows:
    s = (r.get("issue_summary") or "").strip()
    summaries[s or "(空)"] += 1

print("issue_summary 分布：")
for k, v in summaries.most_common():
    print(f"  {k!r}: {v} 題")

# ── 2. review_notes 分布 ──────────────────────────────────────────────────────
print("\nreview_notes 分布（前 20 種）：")
notes_counter = Counter()
for r in rows:
    n = (r.get("review_notes") or "").strip()[:80]
    notes_counter[n or "(空)"] += 1
for k, v in notes_counter.most_common(20):
    print(f"  [{v}] {k!r}")

# ── 3. 翻譯問題模式分析 ───────────────────────────────────────────────────────
SLASH_RE = re.compile(r'[\u4e00-\u9fff]/[\u4e00-\u9fff]')
CITATION_RE = re.compile(r'Shon Harris|Ronald Krutz|CISSP Prep Guide|Gold Edition|pg \d+', re.I)
ENGLISH_HEAVY_RE = re.compile(r'[A-Za-z]{4,}')

slash_count = 0
citation_count = 0
english_heavy = 0
empty_fields = 0
good_count = 0

for r in rows:
    all_zh = " ".join(filter(None, [
        r.get("prompt_zh"), r.get("option_a_zh"), r.get("option_b_zh"),
        r.get("option_c_zh"), r.get("option_d_zh"), r.get("explanation_zh")
    ]))
    if SLASH_RE.search(all_zh):
        slash_count += 1
    if CITATION_RE.search(r.get("explanation_zh") or ""):
        citation_count += 1
    # 英文單字比例
    en_words = ENGLISH_HEAVY_RE.findall(all_zh)
    if len(en_words) > 10:
        english_heavy += 1
    # 空白欄位
    if not (r.get("option_a_zh") or "").strip():
        empty_fields += 1

print(f"\n翻譯問題模式（在 {len(rows)} 道 needs_review 題中）：")
print(f"  斜線並列（中/中）: {slash_count} 題")
print(f"  書名引用殘留    : {citation_count} 題")
print(f"  英文字過多      : {english_heavy} 題")
print(f"  選項空白        : {empty_fields} 題")

# ── 4. 抽樣 5 道題看實際內容 ─────────────────────────────────────────────────
import random
random.seed(42)
sample = random.sample(rows, min(5, len(rows)))

print("\n" + "="*70)
print("抽樣 5 道 needs_review 題目")
print("="*70)

for r in sample:
    print(f"\n[ID={r['id']} Q#{r['question_number']}]")
    print(f"issue_summary: {r.get('issue_summary')!r}")
    print(f"review_notes : {r.get('review_notes')!r}")
    print(f"EN prompt: {r['prompt'][:120]}")
    print(f"ZH prompt: {(r['prompt_zh'] or '')[:120]}")
    for opt in ['a', 'b', 'c', 'd']:
        en = r.get(f'option_{opt}') or ''
        zh = r.get(f'option_{opt}_zh') or ''
        print(f"  ({opt.upper()}) EN: {en[:80]}")
        print(f"       ZH: {zh[:80]}")
    print(f"Correct: {r['answer_key']}")
    en_exp = (r['explanation'] or '')[:200]
    zh_exp = (r['explanation_zh'] or '')[:200]
    print(f"EN exp: {en_exp}")
    print(f"ZH exp: {zh_exp}")
    print("-"*40)

conn.close()
