import pypdf
import re
import json
from pathlib import Path

PDF_PATH = r'C:\Code\CisspWeb\CISSP\鸿鹄论坛_CISSP Official (ISC)2 Practice Tests英文（第3版）p.pdf'
reader = pypdf.PdfReader(PDF_PATH)

CHAPTER_INFO = [
    {"num": 1, "name": "Security and Risk Management", "domain": "Domain 1: 安全與風險管理", "domain_id": 1, "q_start": 22, "q_end": 45, "count": 100},
    {"num": 2, "name": "Asset Security", "domain": "Domain 2: 資產安全", "domain_id": 2, "q_start": 46, "q_end": 69, "count": 100},
    {"num": 3, "name": "Security Architecture and Engineering", "domain": "Domain 3: 安全架構與工程", "domain_id": 3, "q_start": 70, "q_end": 93, "count": 100},
    {"num": 4, "name": "Communication and Network Security", "domain": "Domain 4: 通訊與網路安全", "domain_id": 4, "q_start": 94, "q_end": 117, "count": 100},
    {"num": 5, "name": "Identity and Access Management", "domain": "Domain 5: 身分識別與存取管理 (IAM)", "domain_id": 5, "q_start": 118, "q_end": 141, "count": 100},
    {"num": 6, "name": "Security Assessment and Testing", "domain": "Domain 6: 安全評估與測試", "domain_id": 6, "q_start": 142, "q_end": 165, "count": 100},
    {"num": 7, "name": "Security Operations", "domain": "Domain 7: 安全營運", "domain_id": 7, "q_start": 166, "q_end": 189, "count": 100},
    {"num": 8, "name": "Software Development Security", "domain": "Domain 8: 軟體開發安全", "domain_id": 8, "q_start": 190, "q_end": 215, "count": 100},
    {"num": 9, "name": "Practice Test 1", "domain": "Practice Test 1: 全真模擬測驗 1", "domain_id": 0, "q_start": 216, "q_end": 245, "count": 125},
    {"num": 10, "name": "Practice Test 2", "domain": "Practice Test 2: 全真模擬測驗 2", "domain_id": 0, "q_start": 246, "q_end": 273, "count": 125},
    {"num": 11, "name": "Practice Test 3", "domain": "Practice Test 3: 全真模擬測驗 3", "domain_id": 0, "q_start": 274, "q_end": 303, "count": 125},
    {"num": 12, "name": "Practice Test 4", "domain": "Practice Test 4: 全真模擬測驗 4", "domain_id": 0, "q_start": 304, "q_end": 331, "count": 125},
]

def clean_q_page(raw: str) -> str:
    raw = re.sub(r'fôY[^\n]*', '', raw)
    raw = re.sub(r'Q~Ü[^\n]*', '', raw)
    raw = re.sub(r'[\x00-\x1f\x7f-\xff]*Q~Ü.*?173456730', '', raw)
    raw = re.sub(r'^\s*\d+\s+Chapter\s+\d+.*?$', '', raw, flags=re.M | re.I)
    raw = re.sub(r'^\s*Chapter\s+\d+.*?\d+\s*$', '', raw, flags=re.M | re.I)
    raw = re.sub(r'^\s*Practice\s+Test\s+\d+.*?$', '', raw, flags=re.M | re.I)
    raw = re.sub(r'^\s*\d+\s+Practice\s+Test\s+\d+.*?$', '', raw, flags=re.M | re.I)
    while re.search(r'(\d)\s+(\d)', raw):
        raw = re.sub(r'(\d)\s+(\d)', r'\1\2', raw)
    while re.search(r'(\d+)\s*\n\s*\.', raw):
        raw = re.sub(r'(\d+)\s*\n\s*\.', r'\1.', raw)
    raw = re.sub(r'(\d+)\.\s*\n\s*', r'\1. ', raw)
    raw = re.sub(r'([A-D])\s*\n\s*\.', r'\1.', raw)
    raw = re.sub(r'([A-D])\.\s*\n\s*', r'\1. ', raw)
    raw = re.sub(r"([A-Za-z]+)[’']\s*\n\s*s\b", r"\1's", raw)
    return raw

def extract_all_questions() -> dict[int, dict[int, dict]]:
    all_qs = {}
    for ch in CHAPTER_INFO:
        ch_num = ch["num"]
        ch_text = ""
        for p in range(ch["q_start"], ch["q_end"] + 1):
            ch_text += "\n" + clean_q_page(reader.pages[p].extract_text() or "")
        
        pos = 0
        q_spans = []
        for q_num in range(1, ch["count"] + 1):
            window = ch_text[pos : pos + 4000]
            patterns = [
                rf"(?:^|\n)\s*{q_num}\.\s+",
                rf"(?<=\.\s){q_num}\.\s+",
                rf"(?<=\b){q_num}\.\s+",
                rf"{q_num}\.\s+(?=[A-Z])",
            ]
            for pat in patterns:
                m = re.search(pat, window)
                if m:
                    abs_start = pos + m.start()
                    q_spans.append((q_num, abs_start))
                    pos = abs_start + len(str(q_num)) + 1
                    break
        
        parsed_qs = {}
        for i in range(len(q_spans)):
            q_num = q_spans[i][0]
            start = q_spans[i][1]
            end = q_spans[i+1][1] if i + 1 < len(q_spans) else len(ch_text)
            block = ch_text[start:end].strip()
            block = re.sub(rf"^{q_num}\.\s*", "", block).strip()
            
            opt_matches = list(re.finditer(r"(?:^|\n)\s*([A-D])\.\s+", block))
            if len(opt_matches) >= 4:
                stem = block[:opt_matches[0].start()].strip()
                opts = {}
                for j in range(4):
                    label = opt_matches[j].group(1)
                    s = opt_matches[j].end()
                    e = opt_matches[j+1].start() if j+1 < len(opt_matches) else len(block)
                    opts[label] = re.sub(r"\s+", " ", block[s:e]).strip()
                parsed_qs[q_num] = {
                    "num": q_num,
                    "stem": re.sub(r"\s+", " ", stem).strip(),
                    "a": opts.get("A", ""),
                    "b": opts.get("B", ""),
                    "c": opts.get("C", ""),
                    "d": opts.get("D", ""),
                    "special": False,
                }
            else:
                parsed_qs[q_num] = {
                    "num": q_num,
                    "stem": re.sub(r"\s+", " ", block).strip(),
                    "a": "", "b": "", "c": "", "d": "",
                    "special": True,
                }
        all_qs[ch_num] = parsed_qs
    return all_qs

def clean_ans_page(raw: str) -> str:
    raw = re.sub(r'fôY[^\n]*', '', raw)
    raw = re.sub(r'Q~Ü[^\n]*', '', raw)
    raw = re.sub(r'[\x00-\x1f\x7f-\xff]*Q~Ü.*?173456730', '', raw)
    raw = re.sub(r'(?:Chapter\s+\d+:[^\n]*?|Practice\s+Test\s+\d+[^\n]*?)(?:3\d\d|4\d\d)\s*', '\n', raw, flags=re.I)
    raw = re.sub(r'(?:3\d\d|4\d\d)\s+Appendix\s*[■•-]\s*Answers\s*', '\n', raw, flags=re.I)
    raw = re.sub(r'Appendix\s*[■•-]\s*Answers\s*(?:3\d\d|4\d\d)?\s*', '\n', raw, flags=re.I)
    while re.search(r'(\d)\s+(\d)', raw):
        raw = re.sub(r'(\d)\s+(\d)', r'\1\2', raw)
    while re.search(r'(\d+)\s*\n\s*\.', raw):
        raw = re.sub(r'(\d+)\s*\n\s*\.', r'\1.', raw)
    raw = re.sub(r'([A-D])\s*\n\s*\.', r'\1.', raw)
    raw = re.sub(r'([A-D]),\s*\n\s*([A-D])', r'\1, \2', raw)
    return raw

def extract_all_answers() -> dict[int, dict[int, dict]]:
    full_ans_text = ""
    for p in range(332, 478):
        full_ans_text += f"\n<<<PAGE_{p}>>>\n" + clean_ans_page(reader.pages[p].extract_text() or "")
        
    headings = [
        (1, r"(?i)Chapter\s+1\s*:\s*Security and Risk\s+Management"),
        (2, r"(?i)Chapter\s+2\s*:\s*Asset Security"),
        (3, r"(?i)Chapter\s+3\s*:\s*Security Architecture\s+and\s+Engineering"),
        (4, r"(?i)Chapter\s+4\s*:\s*Communication and\s+Network\s+Security"),
        (5, r"(?i)Chapter\s+5\s*:\s*Identity and\s+Access\s+Management"),
        (6, r"(?i)Chapter\s+6\s*:\s*Security Assessment\s+and\s+Testing"),
        (7, r"(?i)Chapter\s+7\s*:\s*Security Operations"),
        (8, r"(?i)Chapter\s+8\s*:\s*Software Development\s+Security"),
        (9, r"(?i)Chapter\s+9\s*:\s*Practice\s*Test\s*1"),
        (10, r"(?i)Chapter\s+10\s*:\s*Practice\s*Test\s*2"),
        (11, r"(?i)(?:Chapter\s+11\s*:\s*)?Practice\s*Test\s*3"),
        (12, r"(?i)Chapter\s+12\s*:\s*Practice\s*Test\s*4"),
    ]
    
    positions = []
    for ch_idx, pattern in headings:
        m = re.search(pattern, full_ans_text)
        if m:
            positions.append((ch_idx, m.start()))
        else:
            print(f"FAILED heading for Ch {ch_idx}")
    positions.append((13, len(full_ans_text)))
    
    all_ans = {}
    for i in range(len(positions) - 1):
        ch_num = positions[i][0]
        ch_text = full_ans_text[positions[i][1]:positions[i+1][1]]
        expected = 100 if ch_num <= 8 else 125
        ans_map = {}
        matches = list(re.finditer(rf"\n\s*(\d{{1,3}})\.\s+(.*?)(?=\n\s*(?:[1-9]\d?|1\d\d)\.\s+|\Z)", "\n" + ch_text, re.S))
        for m in matches:
            num = int(m.group(1))
            if 1 <= num <= expected and num not in ans_map:
                body = m.group(2).strip()
                key_m = re.match(r"^([A-D](?:\s*,\s*[A-D])*)\s*\.\s*(.*)", body, re.S)
                if key_m:
                    ans_key = key_m.group(1).replace(" ", "")
                    exp = key_m.group(2).strip()
                else:
                    ans_key = ""
                    exp = body
                if ch_num == 3 and num == 31 and not ans_key:
                    ans_key = "B"
                ans_map[num] = {
                    "key": ans_key,
                    "explanation": re.sub(r"\s+", " ", exp).strip()
                }
        all_ans[ch_num] = ans_map
        
    # Chapter 10 Question 1 manual completion if missing
    if 1 not in all_ans[10] or not all_ans[10][1].get("explanation"):
        all_ans[10][1] = {
            "key": "D",
            "explanation": "The recovery point objective (RPO) identifies the maximum amount of data, measured in time, that may be lost during a recovery effort. The recovery time objective (RTO) is the amount of time expected to return an IT service or component to operation after a failure. Maximum tolerable downtime (MTD) is the total amount of time that an organization can function without the affected service or component. Mean time between failures (MTBF) measures component reliability."
        }
    return all_ans

print("Extracting all questions...")
all_questions = extract_all_questions()
print("Extracting all answers...")
all_answers = extract_all_answers()

merged_questions = []
id_counter = 1

for ch in CHAPTER_INFO:
    ch_num = ch["num"]
    qs = all_questions[ch_num]
    ans = all_answers[ch_num]
    print(f"Chapter {ch_num:2d} ({ch['name'][:25]:<25}): Qs={len(qs)}/{ch['count']}, Ans={len(ans)}/{ch['count']}")
    
    for num in range(1, ch["count"] + 1):
        q_item = qs.get(num, {})
        a_item = ans.get(num, {})
        
        merged_questions.append({
            "id": id_counter,
            "chapter": ch_num,
            "chapter_name": ch["name"],
            "question_number": num,
            "domain": ch["domain"],
            "domain_id": ch["domain_id"],
            "q_en": q_item.get("stem", ""),
            "a_en": q_item.get("a", ""),
            "b_en": q_item.get("b", ""),
            "c_en": q_item.get("c", ""),
            "d_en": q_item.get("d", ""),
            "ans": a_item.get("key", ""),
            "exp_en": a_item.get("explanation", ""),
            "special": q_item.get("special", False),
            "source_bank": "official-practice-tests-3rd",
            "source_reference": f"CISSP Official (ISC)2 Practice Tests (3rd ed) - Chapter {ch_num}, Q{num}",
        })
        id_counter += 1

print(f"\nTOTAL MERGED QUESTIONS: {len(merged_questions)} / 1300")
empty_ans = [q for q in merged_questions if not q['ans']]
empty_exp = [q for q in merged_questions if not q['exp_en']]
print(f"Questions with empty ans key: {len(empty_ans)}")
print(f"Questions with empty explanation: {len(empty_exp)}")

out_file = Path(r'c:\Code\CisspWeb\content\official_practice_tests_3rd_en.json')
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(json.dumps(merged_questions, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"Successfully saved to: {out_file}")
