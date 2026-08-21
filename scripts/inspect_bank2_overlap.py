import json, sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

q_json = json.load(open('questions.json', encoding='utf-8'))
json_ids = set(q['id'] for q in q_json)

conn = sqlite3.connect('data/cissp.db')
cur = conn.cursor()

cur.execute("SELECT id, source_reference FROM practice_questions WHERE bank_id = 2")
bank2_rows = cur.fetchall()

in_json = [r for r in bank2_rows if r[0] in json_ids]
not_in_json = [r for r in bank2_rows if r[0] not in json_ids]

print(f"Total Bank 2 questions in DB: {len(bank2_rows)}")
print(f"Already in questions.json: {len(in_json)} (IDs: {[r[0] for r in in_json[:10]]}...)")
print(f"Not yet in questions.json: {len(not_in_json)} (IDs: {[r[0] for r in not_in_json[:10]]}...)")

# Breakdown of the 347 unadded questions by chapter
from collections import Counter
chapter_counts = Counter(r[1].split('|')[1].strip() + ' | ' + r[1].split('|')[2].strip() if '|' in r[1] else r[1] for r in not_in_json)
print("\nUnadded questions by Chapter:")
for ch, cnt in chapter_counts.most_common():
    print(f"  {cnt:>3} Qs: {ch}")
