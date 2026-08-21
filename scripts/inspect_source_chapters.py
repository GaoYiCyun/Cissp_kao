import sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()

cur.execute("""
    SELECT bank_id, COUNT(*) 
    FROM practice_questions 
    GROUP BY bank_id
""")
print("Questions by bank_id in DB:")
for r in cur.fetchall():
    print(r)

cur.execute("""
    SELECT source_reference, COUNT(*)
    FROM practice_questions
    GROUP BY source_reference
    ORDER BY COUNT(*) DESC
""")
print("\nQuestions by source_reference:")
for r in cur.fetchall():
    print(r)
