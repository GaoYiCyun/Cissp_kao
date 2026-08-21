import sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()

cur.execute("""
    SELECT id, question_number, bank_id, source_reference, issue_summary, is_disabled, needs_review, prompt_zh
    FROM practice_questions
    WHERE is_disabled = 1
    LIMIT 30
""")

print("Disabled questions in DB sample:")
for r in cur.fetchall():
    qid, qnum, bank, src, issue, dis, rev, prompt_zh = r
    print(f"ID={qid} (Q#{qnum}) Bank={bank} | Issue: {issue} | Prompt: {prompt_zh[:50] if prompt_zh else '(None)'}")

cur.execute("""
    SELECT issue_summary, COUNT(*)
    FROM practice_questions
    WHERE is_disabled = 1
    GROUP BY issue_summary
""")
print("\nDisabled breakdown by issue_summary:")
for r in cur.fetchall():
    print(r)
