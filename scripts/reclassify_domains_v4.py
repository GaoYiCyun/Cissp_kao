import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')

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

def determine_domain(q):
    qid = q['id']
    if qid == 1135:
        return None  # Disable off-topic question

    prompt = (q.get('q', '') or '') + ' ' + (q.get('q_en', '') or '')
    options = " ".join([q.get('a',''), q.get('b',''), q.get('c',''), q.get('d','')])
    exp = (q.get('exp', '') or '') + ' ' + (q.get('detailed_exp', '') or '')
    full_text = prompt + ' ' + options + ' ' + exp

    # Priority 1: High-confidence prompt patterns
    
    # Domain 6: Testing, Audits, Scans, Exercises
    if re.search(r'penetration test|pen test|vulnerability scan|black box|white box|gray box|double blind|rules of engagement|fuzz testing|fuzzing|sast|dast|misuse case|synthetic transaction|tabletop exercise|walkthrough test|simulation test|parallel test|full interruption|soc [123]|security audit|滲透測試|弱點掃描|黑箱|白箱|灰箱|雙盲測試|模糊測試|靜態分析|動態分析|演練|兵棋推演|預演測試|平行測試|中斷測試|安全性稽核|日誌稽核', prompt, re.I):
        return 6

    # Domain 8: SDLC, Coding Flaws, Web Attacks, DB Security, Malware
    if re.search(r'sdlc|software development|waterfall|scrum|spiral model|cmmi|polyinstantiation|owasp|sql injection|sqli|cross-site|xss|csrf|buffer overflow|tocttou|time of check|race condition|memory leak|input validation|parameterized query|java applet|activex|compiler|interpreter|source code|malware|virus|worm|trojan|rootkit|logic bomb|ransomware|zero-day|資料隱匿|多重實例化|軟體開發生命週期|瀑布模型|敏捷|安全編碼|隱碼攻擊|跨網站|跨站請求|緩衝區溢位|競態條件|惡意程式|特洛伊木馬|電腦病毒|蠕蟲|邏輯炸彈|勒索軟體|軟體成熟度', prompt, re.I):
        return 8

    # Domain 7: Forensics, Incident Handling, DR Sites, Backups, Patch/Change Management, SIEM, Honeypots
    if re.search(r'digital forensic|forensic|chain of custody|order of volatility|locard|incident response|incident handling|hot site|warm site|cold site|mirrored site|reciprocal agreement|full backup|differential backup|incremental backup|patch management|change management|siem|honeypot|honeynet|鑑識|數位鑑識|保管鏈|證據鏈|揮發性順序|事件應變|事件處理|熱站|溫站|冷站|互惠協議|完整備份|差異備份|增量備份|修補程式管理|變更管理|變更控管|變更控制|蜜罐|蜜網|安全資訊與事件管理', prompt, re.I):
        return 7

    # Domain 2: Asset/Data Classification, Data States, Data Roles, Data Sanitization
    if re.search(r'data classification|asset classification|top secret|secret|confidential\b(?!ity)|unclassified|sensitive|private\b(?! key)|data at rest|data in transit|data in use|data in motion|data owner|data custodian|data processor|data controller|data retention|data loss prevention|dlp|data sanitization|media sanitization|degauss|purging|clearing|physical destruction|media destruction|nist sp 800-88|cryptographic erase|資產分類|資料分類|機密等級|極機密|機密\b|儲存中資料|傳輸中資料|使用中資料|資料擁有者|資料保管者|資料保存|資料外洩防護|資料淨化|媒體淨化|消磁|淨除|邏輯清除|實體銷毀|資料抹除', prompt, re.I):
        return 2

    # Domain 3: Security Models, TCSEC, Common Criteria, TCB, Cryptography/PKI, Physical Facilities
    if re.search(r'bell-lapadula|biba|clark-wilson|brewer-nash|chinese wall|lipner|graham-denning|take-grant|state machine model|tcsec|orange book|itsec|common criteria|eal\s*[1-7]|protection profile|security target|trusted computer base|tcb|reference monitor|security kernel|ring [0-3]|covert channel|covert storage|covert timing|cryptograph|symmetric encryption|asymmetric encryption|des|3des|aes|blowfish|rc4|rsa|ecc|elliptic curve|diffie-hellman|md5|sha-[123]|digital signature|pki|public key infrastructure|certificate authority|key escrow|session key|block cipher|stream cipher|cbc|ecb|cfb|ofb|cpted|perimeter security|fence|gate|mantrap|lock|cctv|fire suppression|fire extinguisher|halon|fm-200|water sprinkler|pre-action|hvac|ups|tempest|安全模型|共同準則|評估等級|可信任電腦基底|參考監視器|安全核心|隱藏通道|密碼學|對稱式加密|非對稱加密|公開金鑰|私密金鑰|數位簽章|金鑰代管|區塊加密|串流加密|實體安全|周界防護|旋轉門|防尾隨|滅火器|滅火系統|氣體滅火|灑水系統|空調|不斷電系統|電磁干擾', prompt, re.I):
        return 3

    # Domain 4: Network Protocols, OSI, Firewalls, Routers, Switches, Wireless, Network Attacks
    if re.search(r'osi model|osi layer|physical layer|data link layer|network layer|transport layer|session layer|presentation layer|application layer|tcp/ip|ipv4|ipv6|icmp|arp|rarp|dns|dhcp|snmp|bgp|firewall|packet filtering|stateful inspection|proxy firewall|bastion host|screened subnet|dmz|router|switch|gateway|load balancer|vlan|wireless security|wlan|802\.11|wpa[23]?|wep|802\.1x|eap|vpn|ipsec|ah|esp|ike|sniffing|spoofing|arp poisoning|dns poisoning|mitm|man-in-the-middle|syn flood|smurf|fraggle|ping of death|replay attack|session hijacking|osi\s*七層|實體層|資料鏈結層|網路層|傳輸層|會議層|展示層|應用層|通訊協定|連接埠|防火牆|封包過濾|狀態檢視|屏障子網路|非軍事區|路由器|交換器|無線網路|中間人攻擊|嗅探|阻斷服務攻擊', prompt, re.I):
        return 4

    # Domain 5: IAM, MFA, Biometrics, SSO, Kerberos, Access Control Models (DAC, MAC, RBAC, ABAC)
    if re.search(r'iaaa|identification|authentication|authorization|accountability|factors of authentication|multi-factor|mfa|two-factor|biometric|fingerprint|retina|iris|facial recognition|false acceptance|false rejection|far|frr|cer|equal error|single sign-on|sso|kerberos|kdc|tgt|saml|oauth|openid|ldap|active directory|access control model|dac|discretionary access|mandatory access control|rbac|role-based access|abac|attribute-based|access control list|acl|capability table|provisioning|deprovisioning|身分識別|身分驗證|授權|可歸責性|多因素驗證|生物辨識|指紋|視網膜|虹膜|誤受率|誤拒率|交叉錯誤率|單一登入|存取控制模型|自主存取控制|強制存取控制|角色型存取控制|屬性型存取控制|存取控制清單|能力表|帳號佈建|身分與存取管理|最小權限|最小特權|知其所需', prompt, re.I):
        return 5

    # Domain 1: Risk Management (ALE, SLE, ARO), Governance, Policies, Laws/Ethics, BCP/BIA, Personnel Policies
    if re.search(r'ale|sle|aro|annualized loss expectancy|single loss expectancy|annualized rate of occurrence|risk assessment|risk management|risk treatment|risk mitigation|risk transfer|risk avoidance|risk acceptance|threat modeling|security governance|security policy|security standard|security baseline|security guideline|security procedure|computer crime|intellectual property|copyright|patent|hipaa|gdpr|sox|glba|fisma|ethics|isc2 code of ethics|business continuity plan|bcp|business impact analysis|bia|maximum tolerable downtime|mtd|separation of duties|job rotation|mandatory vacation|background check|nda|aup|cia triad|confidentiality.*integrity.*availability|管理控制|行政控制|資訊安全計畫|安全計畫|高階管理|責任負擔|風險評估|風險管理|年度化損失|單次損失|年度發生率|資安治理|資安政策|資安標準|資安基準|資安指引|資安程序|法規遵循|電腦犯罪|智慧財產|倫理守則|商業持續|營運衝擊分析|最大可容忍中斷時間|職責分離|職務輪調|強制休假|背景調查|安全三要素|可用性|機密性|完整性', prompt, re.I):
        return 1

    # Secondary full text fallback
    if re.search(r'sdlc|software development|agile|waterfall|sql injection|xss|csrf|buffer overflow|tocttou|race condition|malware|virus|worm|trojan|logic bomb|ransomware|軟體開發|隱碼攻擊|跨網站|緩衝區溢位|特洛伊木馬|惡意程式', full_text, re.I):
        return 8
    if re.search(r'digital forensic|chain of custody|order of volatility|incident response|hot site|warm site|cold site|full backup|differential backup|incremental backup|patch management|change management|siem|honeypot|數位鑑識|保管鏈|事件應變|熱站|溫站|冷站|完整備份|差異備份|增量備份|修補程式管理|變更管理|蜜罐', full_text, re.I):
        return 7
    if re.search(r'penetration test|vulnerability scan|fuzz testing|sast|dast|tabletop exercise|simulation test|parallel test|full interruption|security audit|滲透測試|弱點掃描|模糊測試|兵棋推演|平行測試|安全性稽核', full_text, re.I):
        return 6
    if re.search(r'data classification|top secret|secret|confidential\b(?!ity)|data owner|data custodian|data retention|dlp|data sanitization|degauss|purging|clearing|physical destruction|資料分類|極機密|機密\b|資料擁有者|資料保管者|資料保存|資料淨化|消磁|淨除|實體銷毀', full_text, re.I):
        return 2
    if re.search(r'bell-lapadula|biba|clark-wilson|chinese wall|tcsec|orange book|common criteria|tcb|covert channel|cryptograph|symmetric encryption|asymmetric encryption|des|aes|rsa|ecc|diffie-hellman|digital signature|pki|key escrow|cpted|fire suppression|halon|fm-200|hvac|ups|安全模型|共同準則|可信任電腦基底|隱藏通道|密碼學|對稱式|非對稱|公開金鑰|私密金鑰|數位簽章|金鑰代管|實體安全|滅火系統', full_text, re.I):
        return 3
    if re.search(r'osi model|tcp/ip|ipv4|ipv6|icmp|arp|dns|dhcp|firewall|bastion host|screened subnet|dmz|router|switch|wireless security|802\.11|wpa|vpn|ipsec|mitm|syn flood|sniffing|spoofing|osi\s*七層|通訊協定|連接埠|防火牆|路由器|交換器|無線網路|中間人攻擊|嗅探', full_text, re.I):
        return 4
    if re.search(r'iaaa|authentication|authorization|biometric|far|frr|cer|single sign-on|sso|kerberos|kdc|tgt|saml|oauth|ldap|dac|mandatory access|rbac|abac|access control list|acl|身分驗證|生物辨識|誤受率|誤拒率|交叉錯誤率|單一登入|自主存取控制|強制存取控制|角色型存取控制|存取控制清單', full_text, re.I):
        return 5
    if re.search(r'ale|sle|aro|risk assessment|risk management|security governance|security policy|compliance|computer crime|ethics|business continuity|bcp|bia|separation of duties|job rotation|mandatory vacation|風險評估|風險管理|資安政策|法規遵循|倫理守則|商業持續|職責分離|可用性|機密性|完整性', full_text, re.I):
        return 1

    # Book range fallback
    if qid <= 100: return 1
    elif qid <= 200: return 3
    elif qid <= 300: return 3
    elif qid <= 400: return 5
    elif qid <= 500: return 5
    elif qid <= 600: return 7
    elif qid <= 700: return 7
    elif qid <= 800: return 3
    elif qid <= 900: return 3
    elif qid <= 1000: return 4
    elif qid <= 1100: return 1
    elif qid <= 1200: return 7
    elif qid <= 1300: return 5
    elif qid <= 1400: return 8
    else: return 1

# Statistics
counts = {i: 0 for i in range(1, 9)}
disabled = 0
for q in questions:
    dom = determine_domain(q)
    if dom is None:
        disabled += 1
    else:
        counts[dom] += 1

print(f"Total valid questions: {len(questions) - disabled}")
print(f"Disabled questions: {disabled}\n")
print(f"{'Domain':<45} {'Count':>5} {'Percent':>8}")
print(f"{'-'*45} {'-----':>5} {'-------':>8}")
for i in range(1, 9):
    cnt = counts[i]
    pct = cnt / (len(questions) - disabled) * 100
    bar = "█" * int(pct / 2)
    print(f"{DOMAINS[i]:<45} {cnt:>5} {pct:>7.1f}%  {bar}")
