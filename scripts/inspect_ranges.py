import json, sys
sys.stdout.reconfigure(encoding='utf-8')

questions = json.load(open('questions.json', encoding='utf-8'))

print(f"Total questions in questions.json: {len(questions)}")

# Let's check sample questions at different ID ranges
ranges = [
    (1, 100),
    (101, 200),
    (201, 300),
    (301, 400),
    (401, 500),
    (500, 600),
    (601, 700),
    (701, 800),
    (801, 900),
    (901, 1000),
    (1001, 1100),
    (1101, 1200),
    (1201, 1300),
    (1301, 1400),
    (1401, 1472),
]

for start, end in ranges:
    sample = [q for q in questions if start <= q['id'] <= end]
    if sample:
        prompts = [q.get('q', '')[:35] for q in sample[:3]]
        print(f"Range [{start}-{end}] ({len(sample)} Qs):")
        for p in prompts:
            print(f"   - {p}")
