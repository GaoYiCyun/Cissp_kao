import json, sys
sys.stdout.reconfigure(encoding='utf-8')
q = json.load(open('questions.json', encoding='utf-8'))
for item in q:
    if item['id'] == 1135:
        print('Q#1135:')
        print('Domain:', item.get('domain'))
        print('ZH:', item.get('q'))
        print('EN:', item.get('q_en'))
        print('A:', item.get('a'))
        print('B:', item.get('b'))
        print('C:', item.get('c'))
        print('D:', item.get('d'))
        print('Ans:', item.get('ans'))
        print('Exp:', item.get('exp'))
        break
