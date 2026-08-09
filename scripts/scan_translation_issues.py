"""
簡化版：掃描翻譯問題，結果寫入 scan_result.txt
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "scripts" / "scan_result.txt"
lines = []

def log(msg=""):
    lines.append(msg)
    print(msg)

# ── 1. Progress JSON 中的 failed ──────────────────────────────────────────────
log("=" * 70)
log("1. Progress JSON 中的 failed 記錄")
log("=" * 70)

progress_files = list((ROOT / "data").glob("*progress*.json"))
total_failed_in_progress = []

for pf in sorted(progress_files):
    try:
        data = json.loads(pf.read_text(encoding="utf-8"))
        failed = data.get("failed", [])
        if failed:
            log(f"\n[{pf.name}] {len(failed)} 筆失敗：")
            for f in failed:
                qid = f.get("id") or f.get("question_id", "?")
                qnum = f.get("question_number", "?")
                err = str(f.get("error", ""))[:100]
                log(f"  ID={qid} Q#{qnum}: {err}")
                total_failed_in_progress.append({"id": qid, "file": pf.name, "error": err})
    except Exception as exc:
        log(f"  無法讀取 {pf.name}: {exc}")

if not total_failed_in_progress:
    log("  （無記錄到的 JSON 失敗）")

# ── 2. 資料庫直接查詢 ─────────────────────────────────────────────────────────
log("\n" + "=" * 70)
log("2. 資料庫掃描（SQLite 直接查詢）")
log("=" * 70)

import sqlite3

DB_PATH = ROOT / "data" / "cissp.db"
conn = sqlite3.connect(str(DB_PATH))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 總題數
cur.execute("SELECT COUNT(*) FROM practice_questions")
total = cur.fetchone()[0]
log(f"總題數: {total}")

# translation_status 分布
cur.execute("SELECT translation_status, COUNT(*) as n FROM practice_questions GROUP BY translation_status")
log("\ntranslation_status 分布:")
for row in cur.fetchall():
    log(f"  {row['translation_status']}: {row['n']}")

# qa_status 分布
cur.execute("SELECT qa_status, COUNT(*) as n FROM practice_questions GROUP BY qa_status")
log("\nqa_status 分布:")
for row in cur.fetchall():
    log(f"  {row['qa_status']}: {row['n']}")

# 空白 prompt_zh
cur.execute("SELECT id, question_number, prompt FROM practice_questions WHERE (prompt_zh IS NULL OR prompt_zh = '') AND is_disabled = 0")
missing = cur.fetchall()
log(f"\n空白 prompt_zh：{len(missing)} 題")
for row in missing[:10]:
    log(f"  ID={row['id']} Q#{row['question_number']}: {str(row['prompt'])[:80]}")

# 書名引用殘留（Shon Harris 等）
CITATION_PATTERN = "Shon Harris|CISSP PREP Guide|All-in-one|pg [0-9]|page [0-9]|Ronald Krutz|Gold Edition"
cur.execute(f"""
    SELECT id, question_number, explanation_zh
    FROM practice_questions
    WHERE explanation_zh IS NOT NULL
      AND (
        explanation_zh LIKE '%Shon Harris%'
        OR explanation_zh LIKE '%CISSP PREP Guide%'
        OR explanation_zh LIKE '%All-in-one%'
        OR explanation_zh LIKE '%pg %'
        OR explanation_zh LIKE '%Ronald Krutz%'
        OR explanation_zh LIKE '%Gold Edition%'
        OR explanation_zh LIKE '%page %'
      )
    ORDER BY id
""")
citations = cur.fetchall()
log(f"\n解說含書名引用：{len(citations)} 題")
for row in citations[:15]:
    exp = str(row['explanation_zh'])
    match = re.search(r'(Shon Harris|CISSP PREP Guide|All-in-one|pg \d+|Ronald Krutz|Gold Edition|page \d+)', exp, re.IGNORECASE)
    snippet = f"...{match.group(0)}..." if match else exp[:60]
    log(f"  ID={row['id']} Q#{row['question_number']}: {snippet}")

# 斜線並列（中/中 形式）
cur.execute("""
    SELECT id, question_number,
           prompt_zh, option_a_zh, option_b_zh, option_c_zh, option_d_zh, explanation_zh
    FROM practice_questions
    WHERE is_disabled = 0
""")
slash_issues = []
SLASH_RE = re.compile(r'[\u4e00-\u9fff]/[\u4e00-\u9fff]')
all_rows = cur.fetchall()
for row in all_rows:
    combined = " ".join(filter(None, [
        row['prompt_zh'], row['option_a_zh'], row['option_b_zh'],
        row['option_c_zh'], row['option_d_zh'], row['explanation_zh']
    ]))
    matches = SLASH_RE.findall(combined)
    if matches:
        slash_issues.append((row['id'], row['question_number'], matches[:3]))

log(f"\n翻譯含中文斜線並列（如：控制/稽核）：{len(slash_issues)} 題")
for qid, qnum, matches in slash_issues[:15]:
    log(f"  ID={qid} Q#{qnum}: {matches}")

# QA reasons 非空
cur.execute("""
    SELECT id, question_number, qa_status, qa_reasons
    FROM practice_questions
    WHERE qa_reasons IS NOT NULL AND qa_reasons != '{}' AND qa_reasons != ''
    ORDER BY id
    LIMIT 20
""")
qa_issues = cur.fetchall()
log(f"\nqa_reasons 非空（有 QA 記錄問題）：{cur.rowcount if cur.rowcount >= 0 else len(qa_issues)} 筆（顯示前20）")
for row in qa_issues:
    log(f"  ID={row['id']} Q#{row['question_number']} [{row['qa_status']}]: {str(row['qa_reasons'])[:80]}")

# needs_review 旗標
cur.execute("SELECT COUNT(*) FROM practice_questions WHERE needs_review = 1")
needs_review = cur.fetchone()[0]
log(f"\nneeds_review=1 的題目：{needs_review} 題")

# issue_count > 0
cur.execute("SELECT COUNT(*) FROM practice_questions WHERE issue_count > 0")
has_issues = cur.fetchone()[0]
log(f"issue_count > 0 的題目：{has_issues} 題")

cur.execute("SELECT id, question_number, issue_count, issue_summary FROM practice_questions WHERE issue_count > 0 ORDER BY issue_count DESC LIMIT 10")
for row in cur.fetchall():
    log(f"  ID={row['id']} Q#{row['question_number']} issue_count={row['issue_count']}: {str(row['issue_summary'] or '')[:80]}")

conn.close()

# ── 總結 ──────────────────────────────────────────────────────────────────────
log("\n" + "=" * 70)
log("總結")
log("=" * 70)
log(f"Progress JSON 失敗記錄 : {len(total_failed_in_progress)} 筆")
log(f"空白 prompt_zh         : {len(missing)} 題")
log(f"解說含書名引用         : {len(citations)} 題")
log(f"中文斜線並列           : {len(slash_issues)} 題")
log(f"needs_review=1         : {needs_review} 題")
log(f"issue_count > 0        : {has_issues} 題")

# 寫檔
OUTPUT.write_text("\n".join(lines), encoding="utf-8")
print(f"\n結果已寫入: {OUTPUT}")
