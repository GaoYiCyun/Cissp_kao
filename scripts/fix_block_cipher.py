import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
q = json.load(open('questions.json', encoding='utf-8'))
for item in q:
    text = json.dumps(item, ensure_ascii=False)
    if '塊加密' in text:
        qid = item['id']
        print(f'Q#{qid}:')
        for m in re.finditer('塊加密', text):
            start = max(0, m.start()-25)
            end = m.start()+25
            print(f'  ctx: ...{text[start:end]}...')
        # Fix in place
        for field in ['q','a','b','c','d','exp','detailed_exp','opt_a_exp','opt_b_exp','opt_c_exp','opt_d_exp']:
            val = item.get(field) or ''
            new_val = val.replace('塊加密（Block Cipher）', '區塊加密（Block Cipher）').replace('塊加密', '區塊加密')
            if new_val != val:
                item[field] = new_val
                print(f'  Fixed field {field}')

with open('questions.json', 'w', encoding='utf-8') as f:
    json.dump(q, f, ensure_ascii=False, indent=2)
with open('dist_static/questions.json', 'w', encoding='utf-8') as f:
    json.dump(q, f, ensure_ascii=False, indent=2)
print('Done.')
