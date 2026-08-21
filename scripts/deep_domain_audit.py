import json, re, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# Load questions
with open('questions.json', 'r', encoding='utf-8') as f:
    questions = json.load(f)

print(f"Total questions in bank: {len(questions)}")

# Keyword classification rules based on CISSP CBK 8 Domains
DOMAIN_RULES = {
    "Domain 1: 安全與風險管理": {
        "strong": [
            r"bcp", r"bia\b", r"業務持續", r"商業衝擊", r"營運衝擊", r"風險評估", r"風險管理", r"風險處置", r"風險轉移", r"風險接受", r"風險規避",
            r"定性風險", r"定量風險", r"ale\b", r"sle\b", r"aro\b", r"資安政策", r"資安架構方針", r"法規遵循", r"法律責任", r"盡職調查", r"適當注意",
            r"due diligence", r"due care", r"gdpr", r"hipaa", r"sox\b", r"格雷姆", r"脅迫", r"道德準則", r"isc2 道德", r"威脅建模", r"stride", r"dread"
        ],
        "exclude": [r"密碼學", r"防火牆", r"sdlc", r"程式碼", r"軟體開發", r"渗透測試", r"數位鑑識", r"鑑識"]
    },
    "Domain 2: 資產安全": {
        "strong": [
            r"資料分類", r"資料分級", r"機密性分級", r"資料所有者", r"data owner", r"資料保管者", r"data custodian", r"資料生命週期",
            r"消磁", r"degauss", r"資料殘留", r"remanence", r"清除\b", r"抹除", r"消磁", r"物理銷毀", r"焚化", r"破壞", r"800-88",
            r"dlp", r"資料外洩防護", r"數位版權", r"drm", r"資料保留", r"資料標記", r"資料標籤", r"資料處理標準", r"資產盤點"
        ],
        "exclude": []
    },
    "Domain 3: 安全架構與工程": {
        "strong": [
            r"bell-lapadula", r"biba\b", r"clark-wilson", r"brewer-nash", r"中國牆", r"chinese wall", r"安全模型", r"狀態機",
            r"對稱式加密", r"非對稱式加密", r"公鑰", r"私鑰", r"rsa\b", r"aes\b", r"des\b", r"3des", r"橢圓曲線", r"ecc\b", r"diffie-hellman",
            r"雜湊", r"hash", r"sha-", r"md5", r"數位簽章", r"數位憑證", r"pki\b", r"憑證授權", r"crl\b", r"ocsp", r"密碼學",
            r"可信賴計算", r"tcb\b", r"安全核心", r"security kernel", r"環形保護", r"ring 0", r"實體安全", r"cpted", r"門禁", r"滅火系統",
            r"hvac", r"同態加密", r"量子密碼"
        ],
        "exclude": [r"ipsec", r"tls\b", r"ssl\b", r"vpn\b", r"網路協定"]
    },
    "Domain 4: 通訊與網路安全": {
        "strong": [
            r"osi\b", r"tcp/ip", r"網路層", r"傳輸層", r"應用層", r"ipsec", r"ah\b", r"esp\b", r"vpn\b", r"ssl/tls",
            r"防火牆", r"封包過濾", r"狀態檢視", r"次世代防火牆", r"ngfw", r"dmz", r"微分割", r"802.11", r"wpa2", r"wpa3", r"wep\b",
            r"802.1x", r"eap\b", r"arp\b", r"arp 欺騙", r"dns\b", r"dnssec", r"dhcp\b", r"icmp\b", r"snmp\b", r"bgp\b",
            r"syn flood", r"ddos", r"分散式阻斷服務", r"廣域網路", r"局域網路", r"lan\b", r"wan\b", r"sdn\b", r"網路微切分"
        ],
        "exclude": []
    },
    "Domain 5: 身分識別與存取管理 (IAM)": {
        "strong": [
            r"iaaa", r"識別", r"驗證", r"授權", r"不可否認性", r"多因素驗證", r"mfa", r"生物辨識", r"生物特徵", r"指紋", r"虹膜",
            r"存取控制模型", r"dac\b", r"自主存取", r"mac\b", r"強制存取", r"rbac\b", r"基於角色", r"abac\b", r"基於屬性",
            r"單一登入", r"sso\b", r"saml", r"oauth", r"openid", r"kerberos", r"kdc\b", r"tgt\b", r"ticket", r"ldap\b",
            r"radius", r"tacacs", r"pam\b", r"特權存取", r"密碼策略", r"身分生命週期", r"佈建", r"取消佈建", r"最小權限", r"職責區分"
        ],
        "exclude": []
    },
    "Domain 6: 安全評估與測試": {
        "strong": [
            r"滲透測試", r"penetration test", r"黑箱", r"白箱", r"灰箱", r"弱點掃描", r"弱點評估", r"vulnerability scan",
            r"sast", r"靜態程式碼分析", r"dast", r"動態應用程式測試", r"iast", r"模糊測試", r"fuzzing",
            r"日誌審查", r"稽核評估", r"soc 1", r"soc 2", r"soc 3", r"type i\b", r"type ii\b", r"災難復原演練",
            r"桌面演練", r"tabletop", r"模擬測試", r"平行測試", r"中斷測試", r"安全控制評估"
        ],
        "exclude": []
    },
    "Domain 7: 安全營運": {
        "strong": [
            r"事件回應", r"incident response", r"事件處理", r"遏制", r"根除", r"復原", r"事後檢討", r"lessons learned",
            r"數位鑑識", r"forensic", r"證據鏈", r"chain of custody", r"揮發順序", r"order of volatility", r"ediscovery",
            r"冷站", r"cold site", r"溫站", r"warm site", r"熱站", r"hot site", r"鏡像站點", r"mirrored site",
            r"備份", r"完整備份", r"差異備份", r"增量備份", r"修補程式管理", r"patch", r"siem\b", r"soar\b", r"蜜罐", r"honeypot",
            r"蜜網", r"實體營運", r"警衛", r"閉路電視", r"cctv", r"人員安全營運"
        ],
        "exclude": []
    },
    "Domain 8: 軟體開發安全": {
        "strong": [
            r"sdlc", r"軟體開發生命週期", r"敏捷開發", r"agile", r"瀑布模型", r"scrum", r"devsecops", r"ci/cd",
            r"安全編碼", r"輸入驗證", r"參數化查詢", r"輸出編碼", r"owasp", r"sql injection", r"sql 注入", r"xss\b",
            r"跨網站腳本", r"csrf\b", r"跨站請求偽造", r"ssrf\b", r"緩衝區溢位", r"buffer overflow", r"競爭條件", r"race condition",
            r"應用程式控制", r"application control", r"交易完整性", r"transaction integrity", r"acid\b", r"二階段提交",
            r"資料庫安全", r"多實例化", r"polyinstantiation", r"推論攻擊", r"聚合攻擊", r"api 安全", r"軟體測試開發"
        ],
        "exclude": []
    }
}

# Run audit
audit_results = []
domain_distribution = defaultdict(int)

for q in questions:
    qid = q['id']
    cur_domain = q.get('domain', 'Unknown')
    domain_distribution[cur_domain] += 1

    text_to_check = f"{q.get('q', '')} {q.get('q_en', '')} {q.get('a', '')} {q.get('b', '')} {q.get('c', '')} {q.get('d', '')} {q.get('exp', '')} {q.get('detailed_exp', '')}".lower()

    # Score each domain
    domain_scores = {}
    for dom, rules in DOMAIN_RULES.items():
        score = 0
        for kw in rules['strong']:
            matches = len(re.findall(kw, text_to_check, re.IGNORECASE))
            score += matches * 2
        domain_scores[dom] = score

    # Find highest matching domain
    best_dom = max(domain_scores, key=domain_scores.get)
    best_score = domain_scores[best_dom]

    # Check if there is a significant mismatch (score >= 4 and different from current domain)
    cur_score = domain_scores.get(cur_domain, 0)
    if best_score >= 4 and best_dom != cur_domain and (best_score - cur_score >= 3):
        audit_results.append({
            "id": qid,
            "current_domain": cur_domain,
            "suggested_domain": best_dom,
            "cur_score": cur_score,
            "suggested_score": best_score,
            "q_zh": q.get('q', '')[:50] + "...",
            "q_en": q.get('q_en', '')[:50] + "..." if q.get('q_en') else ""
        })

print(f"\n--- Domain Distribution ---")
for d, count in sorted(domain_distribution.items()):
    print(f"  {d}: {count} ({count/len(questions)*100:.1f}%)")

print(f"\nFound {len(audit_results)} potentially misclassified questions out of {len(questions)} total.")

# Write report data
with open('scratch/domain_audit_raw.json', 'w', encoding='utf-8') as f:
    json.dump({
        "total_questions": len(questions),
        "distribution": domain_distribution,
        "mismatches": audit_results
    }, f, ensure_ascii=False, indent=2)
