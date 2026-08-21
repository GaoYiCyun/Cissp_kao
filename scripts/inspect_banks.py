import sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()
cur.execute('SELECT id, name, slug FROM question_banks')
for r in cur.fetchall():
    print(r)

cur.execute('SELECT DISTINCT source_reference FROM practice_questions WHERE source_reference IS NOT NULL AND source_reference != "" LIMIT 20')
print("\nSource references:")
for r in cur.fetchall():
    print(r)
