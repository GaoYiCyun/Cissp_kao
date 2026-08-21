import json, sqlite3, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).parent))

from reclassify_domains_v4 import determine_domain, DOMAINS

Q_FILE = Path('questions.json')
DIST_FILE = Path('dist_static/questions.json')
DB_FILE = Path('data/cissp.db')

questions = json.load(open(Q_FILE, encoding='utf-8'))
print(f"Initial questions: {len(questions)}")

new_questions = []
domain_counts = {i: 0 for i in range(1, 9)}
disabled_ids = []

for q in questions:
    new_dom = determine_domain(q)
    if new_dom is None:
        disabled_ids.append(q['id'])
        print(f"Disabled Q#{q['id']} (off-topic): {q.get('q', '')[:60]}")
    else:
        q['domain'] = DOMAINS[new_dom]
        new_questions.append(q)
        domain_counts[new_dom] += 1

print(f"\nActive questions after cleanup: {len(new_questions)}")
print("\nDomain Distribution:")
for i in range(1, 9):
    cnt = domain_counts[i]
    pct = cnt / len(new_questions) * 100
    bar = "█" * int(pct / 2)
    print(f"  {DOMAINS[i]:<45} {cnt:>5} ({pct:>5.1f}%) {bar}")

# Save questions.json and dist_static/questions.json
with open(Q_FILE, 'w', encoding='utf-8') as f:
    json.dump(new_questions, f, ensure_ascii=False, indent=2)
print(f"\nSaved {Q_FILE}")

with open(DIST_FILE, 'w', encoding='utf-8') as f:
    json.dump(new_questions, f, ensure_ascii=False, indent=2)
print(f"Saved {DIST_FILE}")

# Update SQLite DB
if DB_FILE.exists():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    # Disable off-topic question Q1135
    for did in disabled_ids:
        cur.execute("UPDATE practice_questions SET is_disabled = 1, needs_review = 1, issue_summary = 'Off-topic non-CISSP medical gap analysis question' WHERE id = ?", (did,))
    conn.commit()
    conn.close()
    print(f"Updated data/cissp.db (disabled {len(disabled_ids)} questions).")
