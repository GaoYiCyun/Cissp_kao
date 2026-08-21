import json, sys
sys.stdout.reconfigure(encoding='utf-8')

with open('questions.json', 'r', encoding='utf-8') as f:
    qs = json.load(f)

for q in qs:
    if q.get('id') == 451:
        print("ID:", q['id'])
        print("Domain:", q['domain'])
        print("Q:", q['q'])
        print("Q_EN:", q['q_en'])
        print("A:", q['a'])
        print("B:", q['b'])
        print("C:", q['c'])
        print("D:", q['d'])
        print("ANS:", q['ans'])
        print("EXP:", q['exp'])
        print("DETAILED_EXP:", q.get('detailed_exp', ''))
