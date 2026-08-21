import json, re, sys, os
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

os.makedirs('scratch', exist_ok=True)

with open('questions.json', 'r', encoding='utf-8') as f:
    questions = json.load(f)

print(f"Loaded {len(questions)} questions.")

# Precise CBK Taxonomy with weighted keywords
TAXONOMY = {
    "Domain 1: 安全與風險管理": {
        "exclusive": [
            r"商業衝擊分析", r"業務持續營運計畫", r"bcp\b", r"bia\b", r"定量風險分析", r"定性風險分析",
            r"年度預期損失", r"ale\b", r"單次損失期望值", r"sle\b", r"年度發生率", r"aro\b",
            r"due diligence", r"due care", r"盡職調查", r"適當注意", r"isc2.*道德", r"道德準則",
            r"風險轉移", r"風險規避", r"風險接受", r"風險緩解", r"威脅建模", r"stride\b", r"dread\b",
            r"沙賓法案", r"sox\b", r"hipaa\b", r"gdpr\b", r"格雷姆-里奇", r"glba\b", r"巴塞爾",
            r"資安治理", r"安全管理階層", r"資安政策"
        ],
        "weight": 3
    },
    "Domain 2: 資產安全": {
        "exclusive": [
            r"資料分類", r"資料分級", r"資料生命週期", r"資料所有者", r"data owner", r"資料保管者", r"data custodian",
            r"800-88", r"消磁", r"degauss", r"資料殘留", r"data remanence", r"抹除.*purge", r"淨化.*sanitiz",
            r"加密抹除", r"cryptographic erase", r"實體銷毀", r"焚化", r"破壞.*硬碟", r"資料保留政策",
            r"dlp\b", r"資料外洩防護", r"數位版權管理", r"drm\b", r"靜態資料.*傳輸中資料.*使用中資料",
            r"data at rest", r"data in transit", r"data in use"
        ],
        "weight": 3
    },
    "Domain 3: 安全架構與工程": {
        "exclusive": [
            r"bell-lapadula", r"biba\b", r"clark-wilson", r"brewer-nash", r"中國牆", r"chinese wall",
            r"lipner", r"graham-denning", r"狀態機模型", r"存取控制矩陣", r"tcb\b", r"可信賴計算基底",
            r"security kernel", r"安全核心", r"reference monitor", r"參考監視器", r"ring 0", r"環形保護",
            r"非對稱式加密", r"對稱式加密", r"rsa\b", r"aes\b", r"des\b", r"3des\b", r"橢圓曲線.*ecc",
            r"diffie-hellman", r"數位簽章", r"數位憑證", r"pki\b", r"憑證授權", r"crl\b", r"ocsp\b",
            r"雜湊函數", r"sha-2", r"sha-3", r"md5\b", r"量子密碼", r"同態加密",
            r"cpted\b", r"環境設計預防犯罪", r"捕人陷阱", r"mantrap\b", r"氣體滅火", r"fm-200", r"inergen",
            r"hvac\b", r"法拉第籠", r"tempest\b", r"水管滅火", r"濕式.*乾式.*預動式"
        ],
        "weight": 3
    },
    "Domain 4: 通訊與網路安全": {
        "exclusive": [
            r"osi.*7層", r"實體層.*資料鏈結層.*網路層.*傳輸層", r"tcp/ip\b", r"ipsec\b", r"authentication header",
            r"encapsulating security payload", r"esp\b", r"ah\b", r"ike\b", r"tls\b", r"ssl\b",
            r"封包過濾防火牆", r"狀態檢視防火牆", r"次世代防火牆", r"ngfw\b", r"應用程式防火牆", r"dmz\b", r"非軍事區",
            r"wpa2\b", r"wpa3\b", r"802.11", r"802.1x\b", r"eap-tls", r"peap\b", r"eap-ttls",
            r"syn flood", r"arp 欺騙", r"arp poisoning", r"dns 放大", r"dnssec\b", r"dhcp snooping",
            r"icmp\b", r"snmpv3", r"bgp\b", r"sdn\b", r"網路切片", r"微切分", r"mpls\b"
        ],
        "weight": 3
    },
    "Domain 5: 身分識別與存取管理 (IAM)": {
        "exclusive": [
            r"多因素驗證", r"mfa\b", r"兩步驟驗證", r"生物辨識", r"far\b", r"frr\b", r"cer\b", r"err\b",
            r"自主存取控制", r"dac\b", r"強制存取控制", r"mac\b", r"基於角色的存取控制", r"rbac\b",
            r"基於屬性的存取控制", r"abac\b", r"基於規則", r"rubac\b",
            r"單一登入", r"sso\b", r"saml\b", r"oauth\b", r"openid connect", r"oidc\b",
            r"kerberos\b", r"kdc\b", r"tgt\b", r"ticket granting", r"radius\b", r"tacacs\+",
            r"身分佈建", r"取消佈建", r"jml\b", r"joiner.*mover.*leaver", r"特權帳號管理", r"pam\b",
            r"最小權限原則", r"職責區分", r"separation of duties", r"雙人控制"
        ],
        "weight": 3
    },
    "Domain 6: 安全評估與測試": {
        "exclusive": [
            r"滲透測試", r"penetration test", r"黑箱測試", r"白箱測試", r"灰箱測試",
            r"弱點評估", r"弱點掃描", r"vulnerability assessment", r"vulnerability scan",
            r"靜態應用程式安全測試", r"sast\b", r"動態應用程式安全測試", r"dast\b", r"iast\b",
            r"模糊測試", r"fuzzing\b", r"代碼審查", r"code review",
            r"soc 1\b", r"soc 2\b", r"soc 3\b", r"type i\b", r"type ii\b", r"ssae 18", r"isフォー",
            r"災難復原演練.*桌面", r"tabletop exercise", r"平行測試", r"完全中斷測試", r"模擬演練"
        ],
        "weight": 3
    },
    "Domain 7: 安全維運": {
        "exclusive": [
            r"事件回應生命週期", r"incident response", r"遏制階段", r"根除階段", r"復原階段", r"事後檢討會",
            r"數位鑑識", r"digital forensics", r"證據鏈", r"chain of custody", r"揮發順序", r"order of volatility",
            r"ediscovery\b", r"專家證人", r"傳聞證據",
            r"冷站點", r"cold site", r"溫站點", r"warm site", r"熱站點", r"hot site", r"鏡像站點", r"mirrored site",
            r"完整備份", r"差異備份", r"增量備份", r"修補程式管理", r"patch management",
            r"siem\b", r"soar\b", r"蜜罐", r"honeypot\b", r"蜜網", r"威脅獵捕", r"人員安全輪調", r"強制休假"
        ],
        "weight": 3
    },
    "Domain 8: 軟體開發安全": {
        "exclusive": [
            r"sdlc\b", r"軟體開發生命週期", r"敏捷開發", r"agile\b", r"瀑布模型", r"waterfall\b", r"scrum\b",
            r"devsecops\b", r"ci/cd\b", r"能力成熟度模型", r"cmmi\b",
            r"sql 注入", r"sql injection", r"參數化查詢", r"parameterized query",
            r"跨網站腳本", r"xss\b", r"跨站請求偽造", r"csrf\b", r"伺服器端請求偽造", r"ssrf\b",
            r"緩衝區溢位", r"buffer overflow", r"競爭條件", r"race condition", r"toctou\b",
            r"應用程式控制", r"application control", r"交易完整性", r"transaction integrity", r"acid\b",
            r"二階段提交", r"two-phase commit", r"資料庫推論", r"inference.*aggregation", r"多實例化", r"polyinstantiation",
            r"api 安全", r"rest api", r"soap\b", r"軟體採購安全"
        ],
        "weight": 3
    }
}

# Audit process
mismatches = []
domain_counts = defaultdict(int)

for q in questions:
    qid = q['id']
    cur_domain = q.get('domain', '').strip()
    domain_counts[cur_domain] += 1

    combined_text = f"{q.get('q', '')} {q.get('q_en', '')} {q.get('a', '')} {q.get('b', '')} {q.get('c', '')} {q.get('d', '')} {q.get('exp', '')} {q.get('detailed_exp', '')}"

    scores = {}
    matched_kws = {}
    for d_name, d_conf in TAXONOMY.items():
        s = 0
        hits = []
        for pat in d_conf['exclusive']:
            m = re.findall(pat, combined_text, re.IGNORECASE)
            if m:
                s += len(m) * d_conf['weight']
                hits.append(pat.replace(r'\b', ''))
        scores[d_name] = s
        matched_kws[d_name] = hits

    best_dom = max(scores, key=scores.get)
    best_score = scores[best_dom]
    cur_score = scores.get(cur_domain, 0)

    # Threshold for misclassification:
    # 1. Best domain has strong specific evidence (score >= 6)
    # 2. Best domain is different from current domain
    # 3. Best domain score exceeds current domain score by at least 6
    if best_score >= 6 and best_dom != cur_domain and (best_score - cur_score >= 6):
        mismatches.append({
            "id": qid,
            "current_domain": cur_domain,
            "suggested_domain": best_dom,
            "current_score": cur_score,
            "suggested_score": best_score,
            "matched_keywords": matched_kws[best_dom][:4],
            "q_zh": q.get('q', '')[:70] + ("..." if len(q.get('q', '')) > 70 else ""),
            "q_en": q.get('q_en', '')[:70] + ("..." if len(q.get('q_en', '')) > 70 else "") if q.get('q_en') else ""
        })

print(f"\n--- Total Current Distribution ---")
for d, c in sorted(domain_counts.items()):
    print(f"  {d}: {c} 題 ({c/len(questions)*100:.1f}%)")

print(f"\nHigh-Confidence Mismatches Identified: {len(mismatches)} 題")

# Sort mismatches by ID
mismatches.sort(key=lambda x: x['id'])

with open('scratch/high_confidence_mismatches.json', 'w', encoding='utf-8') as f:
    json.dump(mismatches, f, ensure_ascii=False, indent=2)

# Print first 20 mismatches
for item in mismatches[:20]:
    print(f"[Q#{item['id']:4d}] {item['current_domain'][:8]} -> {item['suggested_domain'][:8]} | KWs: {', '.join(item['matched_keywords'])} | Q: {item['q_zh']}")
