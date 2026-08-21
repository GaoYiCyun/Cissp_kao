"""
大規模批次修正 questions.json 中的問題術語翻譯。
包含更精確的上下文模式比對，避免誤改。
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

# ─────────────────────────────────────────────────────────────────────────────
# 術語替換表：(Pattern, Replacement, is_regex)
# 使用 regex 精確比對邊界，避免誤改含有相同字元的正確詞
# ─────────────────────────────────────────────────────────────────────────────
REPLACEMENTS = [
    # ── 硬體/軟體 ──────────────────────────────────────────────────────────
    (r'軟件',           '軟體',                     False),
    (r'硬件',           '硬體',                     False),

    # ── 資料/資訊 ──────────────────────────────────────────────────────────
    (r'數據庫',         '資料庫',                   False),
    (r'數據',           '資料',                     False),
    (r'信息系統',       '資訊系統',                 False),
    (r'信息安全',       '資訊安全',                 False),
    (r'信息技術',       '資訊科技（IT）',           False),
    (r'信息資產',       '資訊資產',                 False),
    (r'信息',           '資訊',                     False),

    # ── 網路/連結 ──────────────────────────────────────────────────────────
    (r'網絡',           '網路',                     False),
    (r'鏈接',           '連結',                     False),
    (r'超鏈接',         '超連結',                   False),
    (r'端口',           '連接埠（Port）',           False),

    # ── 介面/模組/元件 ─────────────────────────────────────────────────────
    (r'接口',           '介面',                     False),
    (r'模塊',           '模組',                     False),
    (r'文件夾',         '資料夾',                   False),

    # ── 程式/執行 ──────────────────────────────────────────────────────────
    (r'代碼',           '程式碼',                   False),
    (r'字節',           '位元組（Byte）',           False),
    (r'線程',           '執行緒（Thread）',         False),
    (r'緩存',           '快取（Cache）',            False),
    (r'鏡像',           '映像',                     False),

    # ── 演算法 ─────────────────────────────────────────────────────────────
    (r'算法',           '演算法',                   False),

    # ── 雜湊（Hash）─────────────────────────────────────────────────────────
    (r'哈希值',         '雜湊值（Hash Value）',     False),
    (r'哈希',           '雜湊（Hash）',             False),
    (r'散列',           '雜湊（Hash）',             False),
    (r'消息摘要',       '訊息摘要（Message Digest）', False),

    # ── 數位/數字 ──────────────────────────────────────────────────────────
    (r'數字簽名',       '數位簽章（Digital Signature）', False),
    (r'數字證書',       '數位憑證（Digital Certificate）', False),

    # ── 通訊協定 ───────────────────────────────────────────────────────────
    # 只替換單獨出現的「協議」，避免誤改「服務協議（SLA）」等已正確詞
    (r'通訊協議',       '通訊協定',                 False),
    (r'(?<![服務層])協議(?![書])', '協定', True),  # 不改「服務協議書」

    # ── 伺服器/設備 ────────────────────────────────────────────────────────
    (r'服務器',         '伺服器（Server）',         False),
    (r'交換機',         '交換器（Switch）',         False),
    (r'防火墻',         '防火牆（Firewall）',        False),
    (r'虛擬機(?!器)',   '虛擬機器（VM）',           True),  # 不重複替換

    # ── 修補 ───────────────────────────────────────────────────────────────
    (r'補丁',           '修補程式（Patch）',        False),

    # ── 惡意程式 ───────────────────────────────────────────────────────────
    (r'惡意軟件',       '惡意程式（Malware）',      False),
    (r'勒索軟件',       '勒索軟體（Ransomware）',   False),
    (r'間諜軟件',       '間諜程式（Spyware）',      False),
    (r'廣告軟件',       '廣告程式（Adware）',       False),

    # ── 社交工程 ───────────────────────────────────────────────────────────
    (r'社會工程學',     '社交工程（Social Engineering）', False),
    (r'社會工程(?![學])', '社交工程',               True),

    # ── 身分（台灣用法）─────────────────────────────────────────────────────
    (r'身份驗證',       '身分驗證（Authentication）', False),
    (r'身份識別',       '身分識別',                 False),
    (r'身份',           '身分',                     False),

    # ── 稽核 ───────────────────────────────────────────────────────────────
    (r'審計',           '稽核（Audit）',            False),

    # ── 復原/法規遵循 ──────────────────────────────────────────────────────
    # 只改孤立的「合規」，不改「不合規」
    (r'(?<!不)合規(?!性)', '法規遵循（Compliance）', True),
    (r'不合規',         '不符合規範',               False),
    (r'合規性',         '法規遵循（Compliance）',   False),
    (r'恢復(?!期)',      '復原',                     True),  # 不改「恢復期」

    # ── 應變（Response）─────────────────────────────────────────────────────
    (r'事件響應',       '事件應變（Incident Response）', False),
    (r'(?<!電子郵件)響應(?!時間)', '回應', True),

    # ── 使用者/登入/預設 ───────────────────────────────────────────────────
    (r'用戶名',         '使用者名稱',               False),
    (r'用戶端',         '用戶端（Client）',         False),
    (r'用戶',           '使用者',                   False),
    (r'登錄',           '登入',                     False),
    (r'默認',           '預設',                     False),

    # ── 駭客 ───────────────────────────────────────────────────────────────
    (r'黑客',           '駭客（Hacker）',           False),
    (r'肉雞',           '殭屍電腦（Bot）',          False),
]

def apply_all(text: str) -> str:
    if not text:
        return text
    for pattern, replacement, is_regex in REPLACEMENTS:
        if is_regex:
            text = re.sub(pattern, replacement, text)
        else:
            text = text.replace(pattern, replacement)
    return text

print("Starting bulk terminology fix on", len(questions), "questions...")

changed = 0
for item in questions:
    dirty = False
    for field in ALL_FIELDS:
        original = item.get(field) or ''
        if original:
            refined = apply_all(original)
            if refined != original:
                item[field] = refined
                dirty = True
    if dirty:
        changed += 1

print(f"Refined {changed} questions.")

# Save JSON files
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
        new_fields = [apply_all(f) if isinstance(f, str) else (f or '') for f in fields]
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
    print(f"Updated {db_changed} rows in cissp.db")
