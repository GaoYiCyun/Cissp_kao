"""
Second pass: fix remaining issues from first pass.
"""
import json, re, sys, sqlite3
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path('.')
Q_FILE = ROOT / 'questions.json'
DIST_FILE = ROOT / 'dist_static' / 'questions.json'
DB_FILE = ROOT / 'data' / 'cissp.db'

questions = json.load(open(Q_FILE, encoding='utf-8'))
ALL_FIELDS = ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp',
              'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']

SECOND_PASS = [
    # 虛擬機 -> 虛擬機器 (some already have 虛擬機器 after first pass so skip those)
    ('虛擬機（VM）', '虛擬機器（VM）'),
    ('虛擬機)', '虛擬機器)'),

    # 算法 -> 演算法 (first pass already worked but check remaining)
    # It looks like the pass had 算法->演算法 already done. Let's check
    # by just re-running the key ones.

    # 進程 -> 行程/程序 in CISSP context typically means process
    ('進程', '行程（Process）'),

    # 合規 -> double-check remaining 2
    ('合規', '法規遵循（Compliance）'),

    # 鏡像 -> if we replaced with just 映像, need to check context
    # RAID 1 mapping 鏡像 should be 映像 in the disk sense
    # but "disk image" is also 映像 - so it's fine

    # 虛擬機器（VM）（VM）-> de-duplicate the (VM) if double
    ('虛擬機器（VM）（VM）', '虛擬機器（VM）'),
]

def apply_second(text: str) -> str:
    if not text:
        return text
    for old, new in SECOND_PASS:
        text = text.replace(old, new)
    return text

print("Second pass starting...")
changed = 0
for item in questions:
    dirty = False
    for field in ALL_FIELDS:
        original = item.get(field) or ''
        if original:
            refined = apply_second(original)
            if refined != original:
                item[field] = refined
                dirty = True
    if dirty:
        changed += 1

print(f"Second pass refined {changed} questions.")

for path in [Q_FILE, DIST_FILE]:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)
    print(f"Saved {path}")

# Update SQLite DB
if DB_FILE.exists():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, prompt_zh, option_a_zh, option_b_zh, option_c_zh, option_d_zh,
               explanation_zh, detailed_explanation_zh,
               option_a_explanation_zh, option_b_explanation_zh,
               option_c_explanation_zh, option_d_explanation_zh
        FROM practice_questions
    """)
    rows = cur.fetchall()
    db_changed = 0
    for row in rows:
        qid = row[0]
        fields = list(row[1:])
        new_fields = [apply_second(f) if isinstance(f, str) else (f or '') for f in fields]
        if new_fields != fields:
            cur.execute("""
                UPDATE practice_questions
                SET prompt_zh=?, option_a_zh=?, option_b_zh=?, option_c_zh=?, option_d_zh=?,
                    explanation_zh=?, detailed_explanation_zh=?,
                    option_a_explanation_zh=?, option_b_explanation_zh=?,
                    option_c_explanation_zh=?, option_d_explanation_zh=?
                WHERE id=?
            """, (*new_fields, qid))
            db_changed += 1
    conn.commit()
    conn.close()
    print(f"DB: {db_changed} rows updated")

# Final verification
all_text = json.dumps(questions, ensure_ascii=False)
issues = {
    '算法': '演算法',
    '哈希': '雜湊',
    '散列': '雜湊',
    '補丁': '修補程式',
    '協議': '協定',
    '服務器': '伺服器',
    '交換機': '交換器',
    '虛擬機(': '虛擬機器(',
    '惡意軟件': '惡意程式',
    '社會工程': '社交工程',
    '審計': '稽核',
    '合規': '法規遵循',
    '身份': '身分',
    '登錄': '登入',
    '默認': '預設',
    '用戶': '使用者',
    '黑客': '駭客',
}
print("\nFinal check:")
for bad, good in issues.items():
    count = all_text.count(bad)
    if count > 0:
        print(f"  REMAINING [{bad}]: {count} occurrences (should be {good})")
    else:
        print(f"  OK [{bad}]: 0 remaining")
