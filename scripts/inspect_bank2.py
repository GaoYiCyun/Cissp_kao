import sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()

cur.execute("""
    SELECT id, question_number, prompt, prompt_zh, option_a, option_a_zh, answer_key, source_reference, detailed_explanation_zh
    FROM practice_questions
    WHERE bank_id = 2
    LIMIT 10
""")

print("Bank 2 questions sample:")
for row in cur.fetchall():
    qid, qnum, p_en, p_zh, a_en, a_zh, ans, src, exp = row
    print(f"\n[ID {qid} / Q#{qnum}] Src: {src}")
    print(f"  EN: {p_en[:80]}")
    print(f"  ZH: {p_zh[:80] if p_zh else '(No ZH)'}")
    print(f"  Ans: {ans}")
    print(f"  Exp: {exp[:100] if exp else '(No Exp)'}")

cur.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN prompt_zh != '' AND prompt_zh IS NOT NULL THEN 1 ELSE 0 END) as has_zh,
        SUM(CASE WHEN detailed_explanation_zh != '' AND detailed_explanation_zh IS NOT NULL THEN 1 ELSE 0 END) as has_detailed,
        SUM(CASE WHEN is_disabled = 0 THEN 1 ELSE 0 END) as enabled_count
    FROM practice_questions
    WHERE bank_id = 2
""")
print("\nBank 2 summary stats:", cur.fetchone())
