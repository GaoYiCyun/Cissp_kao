import json, sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')

for path in ['questions.json', 'dist_static/questions.json']:
    with open(path, 'r', encoding='utf-8') as f:
        qs = json.load(f)
    for q in qs:
        if q.get('id') == 451:
            q['domain'] = 'Domain 8: 軟體開發安全'
            print(f'Updated {path} Q451 to Domain 8: 軟體開發安全')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(qs, f, ensure_ascii=False, indent=2)

conn = sqlite3.connect('data/cissp.db')
c = conn.cursor()
c.execute("UPDATE practice_questions SET domain = ? WHERE id = 451", ('Domain 8: 軟體開發安全',))
conn.commit()
print(f"Updated db rowcount: {c.rowcount}")
conn.close()
