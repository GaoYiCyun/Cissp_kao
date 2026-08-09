import sqlite3
import json
import sys
import io

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

conn = sqlite3.connect('data/cissp.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 翻譯統計
cur.execute("SELECT COUNT(*) FROM practice_questions")
total = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM practice_questions WHERE prompt_zh IS NOT NULL AND prompt_zh != ''")
with_zh = cur.fetchone()[0]
cur.execute("SELECT translation_status, COUNT(*) as cnt FROM practice_questions GROUP BY translation_status")
statuses = cur.fetchall()
print(f"Total: {total}")
print(f"With ZH: {with_zh} ({with_zh/total*100:.1f}%)")
print("\nTranslation status breakdown:")
for s in statuses:
    print(f"  {s['translation_status']}: {s['cnt']}")

# 看 qa_status 分布
cur.execute("SELECT qa_status, COUNT(*) as cnt FROM practice_questions GROUP BY qa_status")
qa_statuses = cur.fetchall()
print("\nQA status breakdown:")
for s in qa_statuses:
    print(f"  {s['qa_status']}: {s['cnt']}")

# 抽取不同 Domain 的題目 (bank_id)
cur.execute("""
    SELECT pq.id, pq.bank_id, qb.name as bank_name, pq.question_number,
           pq.prompt, pq.prompt_zh,
           pq.option_a, pq.option_a_zh,
           pq.option_b, pq.option_b_zh,
           pq.option_c, pq.option_c_zh,
           pq.option_d, pq.option_d_zh,
           pq.answer_key,
           pq.explanation, pq.explanation_zh,
           pq.translation_status, pq.qa_status, pq.qa_reasons
    FROM practice_questions pq
    LEFT JOIN question_banks qb ON pq.bank_id = qb.id
    WHERE pq.prompt_zh IS NOT NULL AND pq.prompt_zh != ''
    ORDER BY RANDOM()
    LIMIT 5
""")
rows = cur.fetchall()

print("\n" + "="*80)
print("RANDOM SAMPLE - 5 QUESTIONS FOR TRANSLATION REVIEW")
print("="*80)

for i, row in enumerate(rows, 1):
    d = dict(row)
    print(f"\n{'='*80}")
    print(f"[{i}] ID={d['id']} | Bank: {d['bank_name']} (bank_id={d['bank_id']}) | Q#{d['question_number']}")
    print(f"Translation Status: {d['translation_status']} | QA Status: {d['qa_status']}")
    if d['qa_reasons']:
        print(f"QA Reasons: {d['qa_reasons']}")
    print(f"\n--- QUESTION ---")
    print(f"[EN] {d['prompt']}")
    print(f"[ZH] {d['prompt_zh']}")
    print(f"\n--- OPTIONS ---")
    for opt in ['a', 'b', 'c', 'd']:
        en = d.get(f'option_{opt}', '')
        zh = d.get(f'option_{opt}_zh', '')
        print(f"  ({opt.upper()}) EN: {en}")
        print(f"       ZH: {zh}")
    print(f"\n  ★ Correct Answer: {d['answer_key']}")
    print(f"\n--- EXPLANATION ---")
    print(f"[EN] {d['explanation'][:400] if d['explanation'] else 'N/A'}")
    print(f"[ZH] {d['explanation_zh'][:400] if d['explanation_zh'] else 'N/A'}")

conn.close()
