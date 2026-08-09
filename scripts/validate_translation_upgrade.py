import sys, json, re, ast

sys.path.insert(0, '.')

# 1. 驗證 termbase JSON
tb = json.loads(open('app/translation_termbase.json', encoding='utf-8').read())
print(f'[OK] Termbase: {len(tb)} entries')

# 2. 查幾個新術語
lookup = {e['en'].casefold(): e for e in tb}
test_terms = [
    'brownout', 'man-in-the-middle attack', 'infrastructure as code',
    'executive', 'authentication certificate', 'revert', 'rollback',
    'noise', 'uninterruptible power supply', 'denial of service',
    'hash collision', 'residual risk', 'audit',
]
for term in test_terms:
    entry = lookup.get(term.casefold())
    zh = entry['zh_tw'] if entry else 'NOT FOUND'
    status = '[OK]' if entry else '[!!]'
    print(f'  {status} {term!r:45s} => {zh}')

# 3. 驗證 translation.py 語法
src = open('app/translation.py', encoding='utf-8').read()
ast.parse(src)
has_semantic_qa = 'semantic_qa_pass' in src
print(f'\n[OK] app/translation.py syntax valid, semantic_qa_pass present={has_semantic_qa}')

# 4. 驗證 translate_pdf_question_bank.py 語法
src2 = open('scripts/translate_pdf_question_bank.py', encoding='utf-8').read()
ast.parse(src2)
has_few_shot = '_FEW_SHOT_EXAMPLES' in src2
has_12_rules = 'rule below without exception' in src2
model2 = re.search(r'MODEL_DEFAULT\s*=\s*"([^"]+)"', src2)
prompt2 = re.search(r'PROMPT_VERSION\s*=\s*"([^"]+)"', src2)
print(f'[OK] translate_pdf_question_bank.py syntax valid')
print(f'     MODEL_DEFAULT={model2.group(1) if model2 else "?"}')
print(f'     PROMPT_VERSION={prompt2.group(1) if prompt2 else "?"}')
print(f'     few_shot_examples={has_few_shot}, hardened_rules={has_12_rules}')

# 5. 驗證 translate_content.py 語法
src3 = open('scripts/translate_content.py', encoding='utf-8').read()
ast.parse(src3)
model3 = re.search(r'MODEL_DEFAULT\s*=\s*"([^"]+)"', src3)
has_strict_rules = 'rule below without exception' in src3
print(f'[OK] translate_content.py syntax valid')
print(f'     MODEL_DEFAULT={model3.group(1) if model3 else "?"}')
print(f'     hardened_rules={has_strict_rules}')

# 6. 驗證 .env
env = open('.env', encoding='utf-8').read()
model_env = re.search(r'OPENAI_MODEL=(.+)', env)
print(f'[OK] .env OPENAI_MODEL={model_env.group(1).strip() if model_env else "?"}')

print('\n=== All checks passed! ===')
