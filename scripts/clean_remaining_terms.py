import json
from pathlib import Path

for path in [Path('questions.json'), Path('dist_static/questions.json')]:
    questions = json.load(open(path, encoding='utf-8'))
    for q in questions:
        # Q529
        if q['id'] == 529:
            q['q'] = q['q'].replace("對檔案進行消毒可能會損壞檔案", "對檔案進行清除病毒可能會損壞檔案").replace("消毒可能損壞檔案", "清除病毒可能損壞檔案")
            q['b'] = "繼續自動清除病毒"
            q['exp'] = q['exp'].replace("消毒可能損壞檔案", "清除病毒可能損壞檔案")
            q['detailed_exp'] = q['detailed_exp'].replace("消毒（disinfect）", "清除病毒（Disinfect）").replace("消毒流程", "病毒清除流程").replace("原地嘗試消毒", "原地嘗試清除病毒").replace("自動消毒", "自動清除病毒").replace("在原地進行消毒", "在原地進行清除病毒").replace("當消毒/清除存在明確風險", "當清除病毒存在明確風險")
            q['opt_b_exp'] = q['opt_b_exp'].replace("消毒可能損壞檔案", "清除病毒可能損壞檔案").replace("自動消毒", "自動清除病毒")
        
        # Q1408
        if q['id'] == 1408:
            q['b'] = "資料淨化／抹除（Sanitizing）"
            q['detailed_exp'] = q['detailed_exp'].replace("Sanitizing（消毒/資料消除）", "Sanitizing（資料淨化／抹除）").replace("B（消毒）", "B（資料淨化／抹除）").replace("消毒方法無法被確保", "資料淨化方法無法被確保")
            q['opt_b_exp'] = q['opt_b_exp'].replace("B（消毒/資料消除）", "B（資料淨化／抹除）").replace("針對 CD 的消毒", "針對 CD 的資料淨化")

        # Q1409
        if q['id'] == 1409:
            q['b'] = "資料淨化／抹除（Sanitizing）"
            q['detailed_exp'] = q['detailed_exp'].replace("資料清除/消毒（data sanitization）", "資料清除／淨化（Data Sanitization）").replace("資料消毒（Sanitizing）", "資料淨化／抹除（Sanitizing）")
            q['opt_b_exp'] = q['opt_b_exp'].replace("資料消毒（Sanitizing）", "資料淨化／抹除（Sanitizing）")

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)

print("Direct cleanups for Q529, Q1408, Q1409 applied successfully.")
