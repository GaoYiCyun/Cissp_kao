import json, re

questions = json.load(open('questions.json', encoding='utf-8'))

print(f"Total questions: {len(questions)}")

# Standard Domain names used in this project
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

# Rule sets for classifying questions
# We classify by strong signals in English + Chinese prompt, options, and explanations
def classify_question(q):
    # If question is Q#1135, flag to disable/remove
    if q['id'] == 1135:
        return None, "Invalid/Off-topic"

    text = " ".join([
        str(q.get('q', '')),
        str(q.get('q_en', '')),
        str(q.get('a', '')),
        str(q.get('b', '')),
        str(q.get('c', '')),
        str(q.get('d', '')),
        str(q.get('exp', '')),
        str(q.get('detailed_exp', ''))
    ]).lower()

    scores = {i: 0 for i in range(1, 9)}

    # --- DOMAIN 8: Software Development Security ---
    # Strong signals
    if re.search(r'sdlc|software development|agile|waterfall|cmmi|polyinstantiation|owasp|sql injection|cross-site|xss|csrf|buffer overflow|tocttou|time of check|race condition|secure coding|compil|source code|java applet|activex|malware|virus|worm|trojan|rootkit|logic bomb|ransomware|zero-day|資料隱匿|多重實例化|多實例|軟體開發|程式碼|注入攻擊|緩衝區溢位|競態條件|惡意程式|特洛伊木馬|蠕蟲|病毒|邏輯炸彈|零日', text):
        scores[8] += 6

    # --- DOMAIN 7: Security Operations ---
    # Digital Forensics, Incident Handling, Disaster Recovery Sites, Backups, Patch Management, SIEM, IDS/IPS ops, Evidence, Chain of custody
    if re.search(r'digital forensic|chain of custody|order of volatility|locard|incident handling|incident response|hot site|warm site|cold site|mobile site|mirrored site|reciprocal agreement|full backup|differential backup|incremental backup|patch management|change management|siem|honeypot|honeynet|鑑識|數位鑑識|證據鏈|揮發性順序|事件處理|事件應變|熱站|溫站|冷站|行動站|互惠協議|完整備份|差異備份|增量備份|修補程式管理|變更管理|蜜罐|蜜網', text):
        scores[7] += 6

    # --- DOMAIN 6: Security Assessment and Testing ---
    # Penetration testing, vulnerability scanning, code review/SAST/DAST, fuzzing, disaster recovery testing types, SOC reports, security audits
    if re.search(r'penetration test|black box|white box|gray box|vulnerability scan|fuzz|sast|dast|tabletop|simulation test|parallel test|full interruption|read-through|checklist test|soc 1|soc 2|soc 3|security audit|滲透測試|黑箱|白箱|灰箱|弱點掃描|模糊測試|演練|兵棋推演|平行測試|中斷測試|安全性稽核', text):
        scores[6] += 6

    # --- DOMAIN 5: IAM ---
    # Authentication factors, biometrics (FAR, FRR, CER), Passwords, Kerberos, SSO, SAML, OAuth, LDAP, DAC, MAC, RBAC, ABAC, RuBAC, Provisioning
    if re.search(r'biometric|false acceptance|false rejection|crossover error|far|frr|cer|kerberos|kdc|tgt|saml|oauth|openid|sso|single sign-on|ldap|radius|tacacs|mfa|multi-factor|dac|discretionary access|mandatory access|rbac|role-based|abac|attribute-based|access control list|acl|provisioning|身分驗證|生物辨識|誤受率|誤拒率|交叉錯誤率|單一登入|存取控制清單|自主存取控制|強制存取控制|屬性存取控制|角色型存取控制|身分識別|帳號佈建', text):
        # Disambiguate DAC/MAC models vs Domain 3 Bell-LaPadula
        scores[5] += 6

    # --- DOMAIN 4: Communication and Network Security ---
    # OSI layers, TCP/IP, IP, TCP, UDP, ICMP, ARP, DNS, DHCP, Firewalls, Routers, Switches, VPN, IPSec, VLAN, Wireless 802.11, WPA2, WPA3, Sniffing, SYN flood, Spoofing
    if re.search(r'osi model|osi|tcp/ip|ipv4|ipv6|icmp|arp|rarp|dns|dhcp|snmp|bgp|syn flood|smurf|fraggle|packet filter|stateful|proxy firewall|screened subnet|dmz|802\.11|wpa2|wpa3|wep|wlan|vlan|vpn|ipsec|ah|esp|tunnel mode|transport mode|sniffing|spoofing|mitm|man-in-the-middle|中間人攻擊|封包過濾|狀態檢視|屏障子網路|非軍事區|虛擬區域網路|無線網路|通訊協定|連接埠|交換器|路由器|防火牆', text):
        scores[4] += 6

    # --- DOMAIN 3: Security Architecture and Engineering ---
    # Security models (Bell-LaPadula, Biba, Clark-Wilson, Chinese Wall), TCSEC, Common Criteria, TCB, Cryptography (Symmetric, Asymmetric, RSA, AES, DES, Hashes, PKI, Digital Signatures), Physical Security (CPTED, Fences, CCTV, Fire suppression, Halon, FM-200, HVAC, UPS)
    if re.search(r'bell-lapadula|biba|clark-wilson|chinese wall|brewer-nash|tcsec|orange book|common criteria|eal|trusted computer base|tcb|reference monitor|security kernel|covert channel|covert storage|covert timing|symmetric|asymmetric|des|3des|aes|rsa|ecc|diffie-hellman|elliptic curve|md5|sha-|digital signature|pki|certificate authority|ca|crl|ocsp|key escrow|cpted|mantrap|fence|cctv|fire suppression|halon|fm-200|hvac|ups|tempe?st|模型|安全模型|共同準則|評估等級|可信任電腦基底|參考監視器|安全核心|隱藏通道|密碼學|對稱式|非對稱|公開金鑰|私密金鑰|數位簽章|憑證授權|金鑰代管|實體安全|滅火系統|環境控制', text):
        scores[3] += 6

    # --- DOMAIN 2: Asset Security ---
    # Classification levels, Data states, DLP, Data roles (Owner, Custodian), Data Sanitization (Degaussing, Purging, Clearing, Destruction, NIST SP 800-88), Cryptographic erase
    if re.search(r'data classification|asset classification|top secret|secret|confidential|unclassified|sensitive|data at rest|data in transit|data in use|data loss prevention|dlp|data retention|data owner|data custodian|data processor|data sanitization|degauss|purging|clearing|physical destruction|media sanitization|nist sp 800-88|cryptographic erase|資產分類|資料分類|機密等級|極機密|機密|機密性等級|待處理資料|傳輸中資料|儲存中資料|使用中資料|資料外洩防護|資料擁有者|資料保管者|資料淨化|消磁|淨除|清除|實體銷毀|媒體淨化', text):
        scores[2] += 6

    # --- DOMAIN 1: Security and Risk Management ---
    # CIA triad, Governance, Compliance, Regulations (HIPAA, GDPR, SOX, GLBA, FISMA), Ethics, BCP policy concepts, Risk (ALE, SLE, ARO, Risk Treatment, Avoid, Transfer, Mitigate, Accept), Personnel Security policy, Security Policies/Standards/Procedures/Guidelines
    if re.search(r'cia triad|confidentiality|integrity|availability|security governance|compliance|hipaa|gdpr|sox|glba|fisma|computer crime|isc2 code of ethics|ethics|business continuity|bcp|bia|business impact analysis|annualized loss expectancy|ale|single loss expectancy|sle|annualized rate of occurrence|aro|risk assessment|threat modeling|risk mitigation|risk transfer|risk avoidance|risk acceptance|least privilege|need-to-know|separation of duties|job rotation|mandatory vacation|background check|security policy|security standard|security baseline|security guideline|security procedure|機密性|完整性|可用性|資安治理|法規遵循|電腦犯罪|倫理守則|商業持續|風險評估|威脅塑模|風險處置|最小特權|知其所需|職責分離|職務輪調|強制休假|背景調查|資安政策|資安標準|資安基準|資安指引|資安程序', text):
        scores[1] += 4

    # Determine highest score
    best_domain = max(scores, key=scores.get)
    # If no strong signal, default to original domain if it was valid, or Domain 1
    if scores[best_domain] == 0:
        return 1, "Default/Fallback"
    
    return best_domain, f"Score={scores[best_domain]}"

# Test classification
counts = {i: 0 for i in range(1, 9)}
disabled = 0
for q in questions:
    dom_id, reason = classify_question(q)
    if dom_id is None:
        disabled += 1
    else:
        counts[dom_id] += 1

print("\n--- Proposed Domain Distribution ---")
for i in range(1, 9):
    print(f"Domain {i} ({DOMAINS[i]}): {counts[i]} questions ({counts[i]/len(questions)*100:.1f}%)")
print(f"Disabled/Removed: {disabled} questions")
