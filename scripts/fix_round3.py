"""
第三輪修正：
1. 終端 -> 端點（CISSP 語境）
2. 拒絕服務 -> 拒絕服務攻擊（DoS）
3. 管理控管 -> 管控（去累贅）
4. 媒介（Carrier）-> 視上下文還原
5. 連線至網際網路 -> 改回「上網」（日常語境）
6. 簡化過長的 Keyboard/Laboratory attack 標注
7. 殘留的 塊加密 -> 區塊加密
8. 行程 -> 程序 in CISSP context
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

SIMPLE_FIXES = [
    # 去累贅的「管理控管」
    ('管理控管',    '管控'),

    # 過長 keyboard/lab attack 標注簡化
    ('一般鍵盤操作／邏輯存取還原（Keyboard attack）', '常規鍵盤操作還原（Keyboard Attack）'),
    ('實驗室進階取證還原（Laboratory attack）',       '實驗室進階取證還原（Laboratory Attack）'),
    ('常規鍵盤操作還原（Keyboard attack）',           '常規鍵盤操作還原（Keyboard Attack）'),

    # 殘留 塊加密
    ('塊加密（Block Cipher）', '區塊加密（Block Cipher）'),
    ('塊加密',                 '區塊加密'),

    # 拒絕服務 -> 拒絕服務攻擊
    ('拒絕服務攻擊',  '拒絕服務攻擊（DoS）'),   # 先做精確的
    ('阻斷服務攻擊',  '阻斷服務攻擊（DoS）'),
]

REGEX_FIXES = [
    # 終端機/終端設備保留，單獨「終端」才是 endpoint
    (r'終端(?!機|設備|用戶端|模擬|介面|系統|點)', '端點（Endpoint）'),

    # 「拒絕服務」後面沒跟「攻擊」的情況
    (r'拒絕服務(?!攻擊|\s*（DoS）)', '拒絕服務攻擊（DoS）'),
    (r'阻斷服務(?!攻擊|\s*（DDoS）|\s*（DoS）)', '阻斷服務攻擊（DoS）'),

    # 連線至網際網路 -> 上網（在明顯日常語境）
    (r'連線至網際網路(?!進行|存取|資源)', '連線至網際網路'),  # 保留技術語境

    # 行程（Process）在 CISSP 題目語境通常指「程序（Process）」
    # 注意：不能全改，「行程」在某些地方是正確的
    # 僅修改「子程序」「父程序」這類明確術語
    (r'行程（Process）', '程序（Process）'),

    # 媒介（Carrier）中的 Carrier 在 CISSP 媒體語境指媒體
    # 保留較合適的翻譯
    (r'媒介（Carrier）', '媒體（Media）'),

    # 清理雙括號邊緣案例
    (r'（DoS）（DoS）', '（DoS）'),
    (r'（DDoS）（DDoS）', '（DDoS）'),
    (r'（Endpoint）（Endpoint）', '（Endpoint）'),
]

def apply(text: str) -> str:
    if not text:
        return text
    for old, new in SIMPLE_FIXES:
        text = text.replace(old, new)
    for pattern, repl in REGEX_FIXES:
        text = re.sub(pattern, repl, text)
    return text

print("Starting Round 3 fixes...")
changed = 0
for item in questions:
    dirty = False
    for field in ALL_FIELDS:
        original = item.get(field) or ''
        refined = apply(original)
        if refined != original:
            item[field] = refined
            dirty = True
    if dirty:
        changed += 1

print(f"Refined {changed} questions.")

for path in [Q_FILE, DIST_FILE]:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)
    print(f"Saved {path}")

if DB_FILE.exists():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""SELECT id, prompt_zh, option_a_zh, option_b_zh, option_c_zh, option_d_zh,
               explanation_zh, detailed_explanation_zh,
               option_a_explanation_zh, option_b_explanation_zh,
               option_c_explanation_zh, option_d_explanation_zh FROM practice_questions""")
    rows = cur.fetchall()
    db_changed = 0
    for row in rows:
        qid = row[0]
        fields = list(row[1:])
        new_fields = [apply(f) if isinstance(f, str) else (f or '') for f in fields]
        if new_fields != fields:
            cur.execute("""UPDATE practice_questions
                SET prompt_zh=?, option_a_zh=?, option_b_zh=?, option_c_zh=?, option_d_zh=?,
                    explanation_zh=?, detailed_explanation_zh=?,
                    option_a_explanation_zh=?, option_b_explanation_zh=?,
                    option_c_explanation_zh=?, option_d_explanation_zh=?
                WHERE id=?""", (*new_fields, qid))
            db_changed += 1
    conn.commit()
    conn.close()
    print(f"DB: {db_changed} rows updated")

# Final quick check
all_text = json.dumps(questions, ensure_ascii=False)
checks = [
    ('管理控管', '應為管控'),
    ('塊加密', '應為區塊加密'),
    ('拒絕服務(?!攻擊|（DoS）)', '應加「攻擊」'),
    ('終端(?!機|設備|用戶端|模擬|介面|系統|點)', '應為端點'),
]
print("\nFinal verification:")
all_ok = True
for pat, note in checks:
    n = len(re.findall(pat, all_text))
    if n > 0:
        all_ok = False
        print(f"  REMAINING [{pat}]: {n} occurrences")
    else:
        print(f"  OK [{pat}]")
if all_ok:
    print("  All clear!")
