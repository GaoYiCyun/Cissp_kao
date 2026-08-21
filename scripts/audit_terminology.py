import json, re

questions = json.load(open('questions.json', encoding='utf-8'))

search_patterns = [
    (r'消毒', 'Sanitization / Disinfection 譯為消毒'),
    (r'社會工程', 'Social Engineering 應為「社交工程」'),
    (r'魚叉式', 'Spear phishing'),
    (r'踩點', 'Footprinting'),
    (r'足跡', 'Footprint'),
    (r'嗅探', 'Sniffing'),
    (r'中間人', 'MITM'),
    (r'鍵盤攻擊', 'Keyboard attack 應標註「常規鍵盤操作／邏輯存取還原」'),
    (r'實驗室攻擊', 'Laboratory attack 應標註「實驗室進階取證還原」'),
    (r'主媒體', 'Master media 應標註「原版母片／主安裝媒體」'),
    (r'肉雞', 'Bot / Zombie 應為「殭屍電腦」'),
    (r'安全衛生|網路衛生|資安衛生', 'Cyber hygiene'),
    (r'擦除|抹除|淨除|清空', 'Clear / Purge / Erase'),
    (r'金鑰託管|密鑰託管', 'Key escrow 應為「金鑰代管」'),
    (r'密鑰', 'Key 應為「金鑰」'),
    (r'證書', 'Certificate 應為「憑證」'),
    (r'數位簽名', 'Digital signature 應為「數位簽章」'),
    (r'訪問控制', 'Access control 應為「存取控制」'),
    (r'默認', 'Default 應為「預設」'),
    (r'支持', 'Support 應為「支援」'),
    (r'信息安全', 'Information security 應為「資訊安全」'),
    (r'信息', 'Information 應為「資訊」'),
    (r'用戶', 'User 應為「使用者」'),
    (r'登錄', 'Login 應為「登入」'),
    (r'鏈接', 'Link 應為「連結」'),
    (r'網絡', 'Network 應為「網路」'),
    (r'項目', 'Project / Item 應區分「專案／項目」'),
]

print(f"Scanning {len(questions)} questions for Taiwan/CISSP standard terminology...")
for pattern, label in search_patterns:
    regex = re.compile(pattern)
    matched = []
    for q in questions:
        text = json.dumps(q, ensure_ascii=False)
        if regex.search(text):
            matched.append(q['id'])
    print(f"[{label}] Pattern: {pattern} -> {len(matched)} questions: {matched[:8]}")
