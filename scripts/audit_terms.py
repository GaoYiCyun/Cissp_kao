import json

questions = json.load(open('questions.json', encoding='utf-8'))

print(f"Total questions: {len(questions)}")

# Let's specifically inspect all questions containing "消毒"
print("\n" + "="*60)
print("All questions containing '消毒':")
disinfect_matches = [q for q in questions if '消毒' in json.dumps(q, ensure_ascii=False)]
print(f"Total matches: {len(disinfect_matches)}")
for m in disinfect_matches:
    print(f"\n--- Q#{m['id']} (domain: {m.get('domain')}) ---")
    print(f"Prompt (ZH): {m.get('q')}")
    print(f"Prompt (EN): {m.get('q_en')}")
    print(f"Options: A={m.get('a')}, B={m.get('b')}, C={m.get('c')}, D={m.get('d')}")
    print(f"Ans: {m.get('ans')}")
    print(f"Detailed Exp: {m.get('detailed_exp', '')[:200]}...")
