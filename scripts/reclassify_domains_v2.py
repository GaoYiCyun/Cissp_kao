import json, re

questions = json.load(open('questions.json', encoding='utf-8'))

DOMAINS = {
    1: "Domain 1: 安全與風險管理",
    2: "Domain 2: 資產安全",
    3: "Domain 3: 安全架構與工程",
    4: "Domain 4: 通訊與網路安全",
    5: "Domain 5: 身分識別與存取管理 (IAM)",
    6: "Domain 6: 安全評估與測試",
    7: "Domain 7: 安全維運",
    8: "Domain 8: 軟體開發安全",
}

# Domain specific keyword patterns with weights
DOMAIN_RULES = {
    1: [
        # Risk management & formulas
        (r'\b(ale|sle|aro|mtbf|mttf|mttr)\b|annualized loss expectancy|single loss expectancy|annualized rate of occurrence|年度化損失|單次損失|年度發生率|風險評估|風險管理|定量風險|定性風險|風險處置|風險轉移|風險規避|風險緩解|風險接受', 15),
        # Governance & Policies
        (r'security governance|corporate governance|security policy|security standard|security baseline|security guideline|security procedure|資安治理|資安政策|資安標準|資安基準|資安指引|資安程序|政策.*標準.*程序', 12),
        # Law, Regulation, Compliance, Ethics
        (r'computer crime|intellectual property|copyright|patent|trade secret|hipaa|gdpr|sox|glba|fisma|pci.dss|isc2 code of ethics|ethics|法規遵循|電腦犯罪|智慧財產|著作權|專利|營業秘密|倫理守則|隱私法|沙賓法案', 14),
        # Business Continuity (at policy/governance level)
        (r'business continuity plan|bcp|business impact analysis|bia|maximum tolerable downtime|mtd|recovery point objective|rpo|recovery time objective|rto|商業持續|營運衝擊分析|最大可容忍中斷時間', 12),
        # Personnel Security
        (r'separation of duties|job rotation|mandatory vacation|background check|non-disclosure agreement|nda|acceptable use policy|aup|職責分離|職務輪調|強制休假|背景調查|保密協定|可接受使用政策|離職程序|人員安全', 12),
        # CIA Triad fundamental concepts
        (r'cia triad|confidentiality, integrity, and availability|機密性.*完整性.*可用性|安全三要素', 10),
    ],

    2: [
        # Data & Asset Classification
        (r'data classification|asset classification|information classification|top secret|secret|confidential|unclassified|public|sensitive|private|資產分類|資料分類|機密等級|極機密|機密|機密性等級|敏感資訊|公開資訊|分類標籤', 15),
        # Data States
        (r'data at rest|data in transit|data in use|data in motion|儲存中資料|傳輸中資料|使用中資料|靜態資料|動態資料', 14),
        # Data Roles
        (r'data owner|asset owner|data custodian|data processor|data controller|data user|資料擁有者|資料負責人|資料保管者|資料處理者|資料控制者', 15),
        # Privacy & Data Retention & DLP
        (r'data retention|retention schedule|data loss prevention|dlp|data leak|pii|personally identifiable|資料保存|保存期限|資料外洩防護|個人可識別資訊', 14),
        # Data Sanitization / Destruction
        (r'data sanitization|sanitization|media sanitization|degauss|purging|clearing|physical destruction|media destruction|nist sp 800-88|cryptographic erase|資料淨化|媒體淨化|消磁|淨除|邏輯清除|實體銷毀|物理破壞|磁帶銷毀|硬碟銷毀|光碟銷毀|磁介質|資料抹除', 15),
    ],

    3: [
        # Security Models
        (r'bell-lapadula|biba|clark-wilson|brewer-nash|chinese wall|lipner|graham-denning|harrison-ruzzo-ullman|take-grant|state machine model|simple security|star-property|\*-property|no read up|no write down|no read down|no write up|confinement|安全模型|資訊流模型|狀態機模型|不可向上讀取|不可向下寫入', 18),
        # Security Architecture & Evaluation Criteria
        (r'tcsec|orange book|itsec|common criteria|eal\s*[1-7]|protection profile|security target|trusted computer base|tcb|reference monitor|security kernel|ring 0|ring 3|trusted platform module|tpm|covert channel|covert storage|covert timing|共同準則|評估等級|可信任電腦基底|參考監視器|安全核心|特權模式|隱藏通道|隱藏儲存通道|隱藏時序通道', 18),
        # Cryptography
        (r'cryptograph|symmetric encryption|asymmetric encryption|des|3des|aes|blowfish|twofish|rc4|rc5|rc6|rsa|ecc|elliptic curve|diffie-hellman|elgamal|md5|sha-1|sha-2|sha-3|hash function|digital signature|pki|public key infrastructure|certificate authority|ca|crl|ocsp|key escrow|key management|session key|block cipher|stream cipher|cbc|ecb|cfb|ofb|ctr|密碼學|對稱式加密|非對稱加密|公開金鑰|私密金鑰|數位簽章|公開金鑰基礎建設|憑證授權|金鑰代管|連線階段金鑰|區塊加密|串流加密|雜湊函數', 18),
        # Physical Security & Environmental Controls
        (r'physical security|cpted|perimeter security|fence|gate|mantrap|lock|cctv|badge|bollard|lighting|fire suppression|fire extinguisher|halon|fm-200|inergen|water sprinkler|pre-action|deluge|hvac|humidity|power failure|ups|generator|emi|rfi|tempest|faraday cage|實體安全|環境控制|周界防護|圍欄|旋轉門|防尾隨門|捕人陷阱|門禁鎖|滅火系統|氣體滅火|灑水系統|預動作式|預動式|空調|不斷電系統|發電機|電磁干擾|法拉第籠', 16),
    ],

    4: [
        # OSI Model & TCP/IP
        (r'osi model|osi layer|physical layer|data link layer|network layer|transport layer|session layer|presentation layer|application layer|tcp/ip|ipv4|ipv6|icmp|arp|rarp|dns|dhcp|snmp|bgp|rip|ospf|nat|pat|osi\s*七層|實體層|資料鏈結層|網路層|傳輸層|會議層|展示層|應用層|通訊協定|連接埠', 16),
        # Network Devices & Infrastructure
        (r'firewall|packet filtering|stateful inspection|application proxy|next-generation firewall|ngfw|bastion host|screened host|screened subnet|dmz|router|switch|gateway|load balancer|vlan|sdn|mpls|防火牆|封包過濾|狀態檢視|應用程式代理|堡壘主機|屏障子網路|非軍事區|路由器|交換器|閘道器|負載平衡', 16),
        # Wireless & Remote Access & VPN
        (r'wireless security|wlan|802\.11|wep|wpa|wpa2|wpa3|802\.1x|eap|radius|tacacs|vpn|ipsec|ah|esp|ike|tunnel mode|transport mode|ssl/tls vpn|remote access|無線網路|遠端存取|虛擬私有網路', 16),
        # Network Attacks
        (r'sniffing|eavesdropping|spoofing|arp poisoning|dns poisoning|dns spoofing|pharming|mitm|man-in-the-middle|syn flood|smurf|fraggle|ping of death|teardrop|replay attack|session hijacking|dos attack|ddos attack|網路嗅探|中間人攻擊|竊聽|偽造|阻斷服務攻擊|分散式阻斷服務|連線階段劫持|重送攻擊', 16),
    ],

    5: [
        # Identification & Authentication
        (r'iaaa|identification|authentication|authorization|accountability|factors of authentication|multi-factor|mfa|two-factor|2fa|something you know|something you have|something you are|biometric|fingerprint|retina|iris|facial recognition|false acceptance rate|far|false rejection rate|frr|crossover error rate|cer|equal error rate|eer|type i error|type ii error|身分識別|身分驗證|授權|可歸責性|多因素驗證|雙因素驗證|生物辨識|指紋|視網膜|虹膜|誤受率|誤拒率|交叉錯誤率|第一類錯誤|第二類錯誤', 18),
        # SSO, Federation, Identity Protocols
        (r'single sign-on|sso|kerberos|kdc|key distribution center|ticket granting|tgt|tgs|as|saml|oauth|openid connect|oidc|federated identity|federation|ldap|active directory|x\.500|單一登入|聯合身分|身分同盟|憑證票證', 18),
        # Access Control Models & Permissions
        (r'access control model|dac|discretionary access|mandatory access control|mac\b(?! address)|rbac|role-based access|abac|attribute-based access|rule-based|access control list|acl|capability table|provisioning|deprovisioning|privileged access|pam|存取控制模型|自主存取控制|強制存取控制|角色型存取控制|屬性型存取控制|規則型存取控制|存取控制清單|能力表|帳號佈建|權限撤銷|特權存取管理', 18),
    ],

    6: [
        # Security Assessment & Testing
        (r'security assessment|vulnerability assessment|vulnerability scan|penetration test|pen test|black box|white box|gray box|double blind|rules of engagement|roe|cve|cvss|弱點評估|弱點掃描|滲透測試|黑箱測試|白箱測試|灰箱測試|雙盲測試|交戰規則', 18),
        # Code Review & Security Testing Tools
        (r'code review|static analysis|sast|dynamic analysis|dast|interactive application|iast|fuzz testing|fuzzing|misuse case|synthetic transaction|原始碼審查|靜態分析|動態分析|模糊測試|誤用案例|綜合交易', 18),
        # Security Audits & DR/BCP Testing
        (r'security audit|internal audit|external audit|soc 1|soc 2|soc 3|type i report|type ii report|log audit|audit review|dr test|tabletop exercise|walkthrough test|simulation test|parallel test|full interruption test|安全性稽核|內部稽核|外部稽核|日誌稽核|災難復原演練|兵棋推演|預演測試|模擬測試|平行測試|完全中斷測試', 18),
    ],

    7: [
        # Digital Forensics & Investigations
        (r'digital forensic|computer forensic|forensic investigation|evidence|chain of custody|order of volatility|locard|admissibility|hearsay|expert witness|subpoena|search warrant|數位鑑識|電腦鑑識|鑑識調查|證據鏈|保管鏈|揮發性順序|證據開示|傳聞法則|專家證人|傳票|搜查令', 18),
        # Incident Management & Response
        (r'incident response|incident management|incident handling|containment|eradication|recovery|lessons learned|csirt|cert|soc\b(?! report)|事件應變|事件處理|資安事件|遏制|消除|復原|經驗教訓|電腦安全事件應變小組', 18),
        # Disaster Recovery Operations & Backup
        (r'disaster recovery plan|drp|hot site|warm site|cold site|mobile site|mirrored site|reciprocal agreement|full backup|differential backup|incremental backup|grandfather-father-son|offsite storage|electronic vaulting|remote journaling|database shadowing|災難復原計畫|災難復原站|熱站|溫站|冷站|行動站點|互惠協議|完整備份|差異備份|增量備份|異地儲存|電子資料保險庫|遠端日誌|資料庫備援鏡射', 18),
        # Operational Controls & System Monitoring
        (r'patch management|change management|configuration management|vulnerability management|siem|soar|ids\b|ips\b|intrusion detection|intrusion prevention|honeypot|honeynet|修補程式管理|變更管理|組態管理|弱點管理|入侵偵測系統|入侵預防系統|蜜罐|蜜網|安全資訊與事件管理', 16),
    ],

    8: [
        # Software Development Lifecycle
        (r'software development life cycle|sdlc|waterfall|agile|scrum|devops|devsecops|spiral model|rapid application development|rad|cmmi|capability maturity model|ide|version control|軟體開發生命週期|瀑布模型|敏捷開發|螺旋模型|軟體成熟度模型|軟體工程', 18),
        # Secure Coding & Vulnerabilities
        (r'owasp top 10|sql injection|sqli|cross-site scripting|xss|cross-site request forgery|csrf|buffer overflow|integer overflow|race condition|time of check to time of use|tocttou|memory leak|input validation|parameterized query|prepared statement|injection attack|安全編碼|隱碼攻擊|跨網站腳本|跨站請求偽造|緩衝區溢位|整數溢位|競態條件|檢查時間與使用時間|記憶體洩漏|輸入驗證|參數化查詢', 18),
        # Database Security & Architecture
        (r'relational database|acid properties|atomicity|consistency|isolation|durability|normalization|polyinstantiation|aggregation attack|inference attack|concurrency control|關聯式資料庫|資料隱匿|多重實例化|聚合攻擊|推論攻擊|並行控制', 18),
        # Software Environment & Malware
        (r'api security|rest api|soap|sandbox|mobile code|java applet|activex|malware|virus|worm|trojan horse|rootkit|logic bomb|ransomware|spyware|adware|botnet|zero-day|沙箱|惡意程式|電腦病毒|蠕蟲|特洛伊木馬|後門程式|匿蹤程式|邏輯炸彈|勒索軟體|間諜程式|廣告軟體|殭屍網路|零日漏洞', 18),
    ]
}

def evaluate_question(q):
    if q['id'] == 1135:
        return None, "Invalid/Off-topic"

    prompt_text = (q.get('q', '') or '') + ' ' + (q.get('q_en', '') or '')
    options_text = " ".join([q.get('a',''), q.get('b',''), q.get('c',''), q.get('d','')])
    exp_text = (q.get('exp', '') or '') + ' ' + (q.get('detailed_exp', '') or '')

    scores = {i: 0 for i in range(1, 9)}

    for dom_id, rules in DOMAIN_RULES.items():
        for pat, weight in rules:
            # Check prompt (highest weight x3)
            if re.search(pat, prompt_text, re.IGNORECASE):
                scores[dom_id] += weight * 3
            # Check options (weight x2)
            if re.search(pat, options_text, re.IGNORECASE):
                scores[dom_id] += weight * 2
            # Check explanation (weight x1)
            if re.search(pat, exp_text, re.IGNORECASE):
                scores[dom_id] += weight * 1

    # Get max score
    best_dom = max(scores, key=scores.get)
    best_score = scores[best_dom]

    if best_score == 0:
        # Fallback to original domain if it was 1-8
        orig = q.get('domain', '')
        for i in range(1, 9):
            if f"Domain {i}" in orig:
                return i, "Original fallback (0 score)"
        return 1, "Default fallback"

    return best_dom, f"Score: {best_score} (scores: {dict(filter(lambda x: x[1]>0, scores.items()))})"

# Evaluate all
domain_distribution = {i: 0 for i in range(1, 9)}
disabled_count = 0
reclassified = []

for q in questions:
    new_dom, note = evaluate_question(q)
    if new_dom is None:
        disabled_count += 1
    else:
        domain_distribution[new_dom] += 1
        orig_dom = q.get('domain', '')
        if f"Domain {new_dom}" not in orig_dom:
            reclassified.append((q['id'], orig_dom, DOMAINS[new_dom], q.get('q', '')[:60]))

print("=== NEW DOMAIN DISTRIBUTION ===")
total = len(questions) - disabled_count
for i in range(1, 9):
    cnt = domain_distribution[i]
    pct = cnt / total * 100
    bar = "█" * int(pct / 2)
    print(f"Domain {i} ({DOMAINS[i]}): {cnt:>4} ({pct:>5.1f}%) {bar}")

print(f"\nDisabled/Off-topic: {disabled_count}")
print(f"Total reclassified questions: {len(reclassified)}")

print("\nSample reclassified questions:")
for qid, orig, new, prompt in reclassified[:15]:
    print(f"  Q#{qid}: {orig[:25]} -> {new[:25]} | {prompt}")
