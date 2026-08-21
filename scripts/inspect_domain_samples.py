import json, sys, os
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).parent))

from reclassify_domains_v3 import determine_domain, DOMAINS

questions = json.load(open('questions.json', encoding='utf-8'))

samples = {i: [] for i in range(1, 9)}
for q in questions:
    dom = determine_domain(q)
    if dom is not None:
        samples[dom].append(q)

for i in range(1, 9):
    print(f"\n==================================================")
    print(f"{DOMAINS[i]} (Total: {len(samples[i])} questions)")
    print(f"==================================================")
    for q in samples[i][:4]:
        print(f"  [Q#{q['id']}] {q.get('q', '')[:70]}")
        print(f"      Ans: {q.get('ans')} | {q.get('exp', '')[:60]}...")
