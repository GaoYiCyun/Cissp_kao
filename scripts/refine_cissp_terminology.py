import json
import re
import sqlite3
from pathlib import Path

# Load questions.json
q_file = Path('questions.json')
questions = json.load(open(q_file, encoding='utf-8'))

# Standard CISSP / Taiwan Infosec Terminology Replacements
TERMINOLOGY_REPLACEMENTS = [
    # 1. Sanitization & Disinfection
    (r'磁介質（magnetic media）的消毒（sanitization）', '磁性媒體的資料淨化／抹除（Sanitization）'),
    (r'磁介質的消毒', '磁性媒體的資料淨化／抹除'),
    (r'資料消毒', '資料淨化／抹除（Sanitization）'),
    (r'進行消毒（disinfect）', '清除病毒（Disinfect）'),
    (r'自動消毒（automated disinfection）', '自動病毒清除（Automated Disinfection）'),
    (r'自動消毒', '自動病毒清除'),
    (r'消毒（disinfect）', '清除病毒（Disinfect）'),
    (r'消毒（sanitization）', '資料淨化（Sanitization）'),
    (r'消毒／去除（sanitization）', '資料淨化／抹除（Sanitization）'),
    (r'消毒/資料消除', '資料淨化／抹除'),
    (r'安全消毒', '安全資料淨化／抹除'),
    (r'對該檔案進行消毒', '對該檔案進行病毒清除'),
    (r'對檔案進行消毒', '對檔案進行病毒清除'),
    (r'消毒流程', '病毒清除流程'),
    (r'消毒可能損壞檔案', '病毒清除可能損壞檔案'),
    (r'在原地嘗試消毒', '在原地嘗試清除病毒'),
    (r'在原地進行消毒', '在原地進行病毒清除'),
    (r'消毒後在不同攻擊者', '資料淨化後在不同攻擊者'),
    (r'消毒後資料還', '資料淨化後資料還'),
    (r'消毒方法', '資料淨化方法'),

    # 2. Keyboard & Laboratory Attack terminology in Clearing vs Purging
    (r'鍵盤攻擊（keyboard attack）', '一般鍵盤操作／邏輯存取還原（Keyboard attack）'),
    (r'實驗室攻擊（laboratory attack）', '實驗室進階取證還原（Laboratory attack）'),
    (r'對「鍵盤攻擊（keyboard attack）」不可復原', '對「一般鍵盤操作／邏輯存取還原（Keyboard attack）」不可復原'),
    (r'對「實驗室攻擊（laboratory attack）」也不可復原', '即使使用「實驗室進階取證技術（Laboratory attack）」也無法復原'),
    (r'鍵盤攻擊', '常規鍵盤操作還原（Keyboard attack）'),
    (r'實驗室攻擊', '實驗室進階取證還原（Laboratory attack）'),

    # 3. Master Media
    (r'以主媒體中的副本取代該檔案', '從原版母片／主安裝媒體（Master media）還原原始檔案'),
    (r'主媒體（master media）', '原版母片／主安裝媒體（Master media）'),

    # 4. Social Engineering (社會工程 -> 社交工程)
    (r'社會工程學', '社交工程'),
    (r'社會工程', '社交工程'),

    # 5. Keys (密鑰 -> 金鑰)
    (r'公鑰和私鑰', '公鑰與私鑰'),
    (r'非對稱密鑰', '非對稱金鑰'),
    (r'對稱密鑰', '對稱金鑰'),
    (r'公開密鑰', '公開金鑰'),
    (r'私有密鑰', '私有金鑰'),
    (r'會話密鑰', '連線階段金鑰（Session Key）'),
    (r'密鑰託管', '金鑰代管（Key Escrow）'),
    (r'金鑰託管', '金鑰代管（Key Escrow）'),
    (r'密鑰長度', '金鑰長度'),
    (r'密鑰交換', '金鑰交換'),
    (r'密鑰管理', '金鑰管理'),
    (r'密鑰分發', '金鑰發送／分發'),
    (r'密鑰生成', '金鑰生成'),
    (r'密鑰對', '金鑰對'),
    (r'密鑰', '金鑰'),

    # 6. Digital Signatures & Certificates
    (r'數位簽名', '數位簽章'),
    (r'數字簽名', '數位簽章'),

    # 7. Access Control & Login Terms
    (r'訪問控制列表', '存取控制清單（ACL）'),
    (r'訪問控制', '存取控制'),
    (r'登錄名', '使用者名稱'),
    (r'登錄', '登入'),
    (r'退出登入', '登出'),

    # 8. Information Security & Common Taiwan IT terms
    (r'信息系統', '資訊系統'),
    (r'信息安全', '資訊安全'),
    (r'信息技術', '資訊科技'),
    (r'信息資產', '資訊資產'),
    (r'信息', '資訊'),
    (r'用戶名', '使用者名稱'),
    (r'用戶端', '客戶端'),
    (r'用戶群', '使用者群組'),
    (r'用戶', '使用者'),
]

def apply_replacements(text: str) -> str:
    if not isinstance(text, str) or not text:
        return text
    for pattern, repl in TERMINOLOGY_REPLACEMENTS:
        text = re.sub(pattern, repl, text)
    return text

print(f"Starting terminology refinement on {len(questions)} questions...")

changed_questions = 0
for item in questions:
    changed = False
    for field in ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp', 'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']:
        original = item.get(field, '')
        if original:
            refined = apply_replacements(original)
            if refined != original:
                item[field] = refined
                changed = True
    if changed:
        changed_questions += 1

print(f"Refined {changed_questions} questions with Taiwan / CISSP standard terms.")

# Save questions.json
with open('questions.json', 'w', encoding='utf-8') as f:
    json.dump(questions, f, ensure_ascii=False, indent=2)

dist_file = Path('dist_static/questions.json')
if dist_file.exists():
    with open(dist_file, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)
print("Updated questions.json and dist_static/questions.json.")

# Also update sqlite database cissp.db so both stay consistent
db_path = Path('data/cissp.db')
if db_path.exists():
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, prompt_zh, option_a_zh, option_b_zh, option_c_zh, option_d_zh, explanation_zh, detailed_explanation_zh, option_a_explanation_zh, option_b_explanation_zh, option_c_explanation_zh, option_d_explanation_zh FROM practice_questions")
    rows = cur.fetchall()
    db_changed = 0
    for row in rows:
        qid = row[0]
        fields = list(row[1:])
        new_fields = [apply_replacements(f) if f else '' for f in fields]
        if new_fields != fields:
            cur.execute("""
                UPDATE practice_questions
                SET prompt_zh = ?, option_a_zh = ?, option_b_zh = ?, option_c_zh = ?, option_d_zh = ?,
                    explanation_zh = ?, detailed_explanation_zh = ?,
                    option_a_explanation_zh = ?, option_b_explanation_zh = ?, option_c_explanation_zh = ?, option_d_explanation_zh = ?
                WHERE id = ?
            """, (*new_fields, qid))
            db_changed += 1
    conn.commit()
    conn.close()
    print(f"Updated {db_changed} practice_questions rows in data/cissp.db.")
