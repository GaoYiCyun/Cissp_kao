import json, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

with open('scratch/high_confidence_mismatches.json', 'r', encoding='utf-8') as f:
    mismatches = json.load(f)

# Map QID -> suggested_domain & reason
realign_map = {m['id']: m for m in mismatches}
print(f"Total realignment rules: {len(realign_map)}")

for filepath in ['questions.json', 'dist_static/questions.json']:
    with open(filepath, 'r', encoding='utf-8') as f:
        questions = json.load(f)
    
    updated_count = 0
    domain_dist = defaultdict(int)

    for q in questions:
        qid = q.get('id')
        if qid in realign_map:
            rule = realign_map[qid]
            old_dom = q.get('domain')
            new_dom = rule['suggested_domain']
            q['domain'] = new_dom
            updated_count += 1
            
            # Enrich detailed explanation with domain breadcrumb if not already present
            breadcrumb = f"【📚 領域考點定位：{new_dom}】"
            detailed_exp = q.get('detailed_exp', '')
            if breadcrumb not in detailed_exp:
                q['detailed_exp'] = f"{breadcrumb}\n{detailed_exp}" if detailed_exp else breadcrumb

        domain_dist[q.get('domain', 'Unknown')] += 1

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)

    print(f"Updated {updated_count} questions in {filepath}")
    print(f"\n--- New Domain Distribution for {filepath} ---")
    for d, count in sorted(domain_dist.items()):
        print(f"  {d}: {count} 題 ({count/len(questions)*100:.1f}%)")

print("\nDomain realignment successfully applied!")
