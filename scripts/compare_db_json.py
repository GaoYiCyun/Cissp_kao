import json, sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

q_json = json.load(open('questions.json', encoding='utf-8'))
json_ids = set(q['id'] for q in q_json)
print(f"Total questions in questions.json: {len(q_json)}")
print(f"Min ID: {min(json_ids)}, Max ID: {max(json_ids)}")

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()
cur.execute("SELECT id FROM practice_questions WHERE is_disabled = 0")
db_enabled_ids = set(r[0] for r in cur.fetchall())
print(f"Total enabled questions in DB: {len(db_enabled_ids)}")
print(f"Min DB ID: {min(db_enabled_ids)}, Max DB ID: {max(db_enabled_ids)}")

# Find which IDs are in DB but not in questions.json
diff_db_not_json = db_enabled_ids - json_ids
print(f"\nQuestions in DB (enabled) but NOT in questions.json: {len(diff_db_not_json)}")
if diff_db_not_json:
    print(f"Sample IDs: {sorted(list(diff_db_not_json))[:20]}")
