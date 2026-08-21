import json, sys, os
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

with open('scratch/high_confidence_mismatches.json', 'r', encoding='utf-8') as f:
    mismatches = json.load(f)

with open('questions.json', 'r', encoding='utf-8') as f:
    all_questions = json.load(f)

# Group by Root Cause Pattern
pattern_groups = {
    "資安架構與經典模型歸屬偏差 (BLP / Biba / Clark-Wilson / TCB)": {
        "desc": "涉及 Bell-LaPadula、Biba、Clark-Wilson 模型、可信賴計算基底 (TCB)、安全核心 (Security Kernel) 或參考監視器。此類題目為 Domain 3 的核心核心理論，過去常因出現「安全政策」或「存取授權」字眼被誤分至 D1 或 D5。",
        "target": "Domain 3: 安全架構與工程",
        "items": []
    },
    "存取控制模型歸屬偏差 (DAC / MAC / RBAC / ABAC)": {
        "desc": "涉及自主存取控制 (DAC)、強制存取控制 (MAC)、角色型存取控制 (RBAC) 或屬性型存取控制 (ABAC)。此類在 CISSP CBK 中屬於 Domain 5 的核心考點，常被誤分至 D1、D3 或 D8。",
        "target": "Domain 5: 身分識別與存取管理 (IAM)",
        "items": []
    },
    "資料庫與應用程式安全控制偏差 (推論 / 聚合 / 多實例化 / 交易完整性)": {
        "desc": "涉及資料庫推論 (Inference)、聚合 (Aggregation)、多實例化 (Polyinstantiation)、交易時間戳記或 ACID 控制。此類屬於 Domain 8 (軟體開發安全) 的應用程式與資料庫安全 controls，常被誤分至 D1 或 D2。",
        "target": "Domain 8: 軟體開發安全",
        "items": []
    },
    "身分驗證與生物辨識技術偏差 (Biometrics / MFA / FAR / FRR)": {
        "desc": "涉及指紋、虹膜、FAR/FRR/CER 錯誤率分析或 Kerberos/SSO。此類屬於 Domain 5 (IAM) 的身分驗證機制，常被誤放在 D3 (實體安全) 或 D1。",
        "target": "Domain 5: 身分識別與存取管理 (IAM)",
        "items": []
    },
    "數位鑑識與事件應變流程偏差 (Forensics / Chain of Custody / Volatility)": {
        "desc": "涉及數位證據鏈 (Chain of Custody)、記憶體揮發順序 (Order of Volatility)、鑑識取證或事件遏制。此類屬於 Domain 7 (安全維運) 的維運應變考點，常因法庭證據被誤分至 D1 (法律)。",
        "target": "Domain 7: 安全維運",
        "items": []
    },
    "安全評估、滲透測試與軟體檢測偏差 (Pentest / SAST / DAST / Fuzzing)": {
        "desc": "涉及黑箱/白箱滲透測試、弱點掃描、SAST/DAST/Fuzzing 檢測或 SOC 報告。此類屬於 Domain 6 (安全評估與測試)，常被誤分至 D7 或 D8。",
        "target": "Domain 6: 安全評估與測試",
        "items": []
    },
    "資產資料銷毀與淨化偏差 (NIST SP 800-88 / 消磁 / 清除 / 抹除)": {
        "desc": "涉及 NIST SP 800-88 媒體清除（Clear, Purge, Destroy）、消磁（Degaussing）與資料殘留（Remanence）。此類屬於 Domain 2 (資產安全) 的資料生命週期控制，常被誤分至 D7 或 D3。",
        "target": "Domain 2: 資產安全",
        "items": []
    },
    "其餘跨領域邊界微調項目": {
        "desc": "其他涉及網路協定 (IPsec/TLS/WPA)、風險評估量化公式 (ALE/SLE/ARO) 等領域邊界優化項目。",
        "target": "對應領域",
        "items": []
    }
}

for m in mismatches:
    s_dom = m['suggested_domain']
    kws = " ".join(m['matched_keywords']).lower()
    q_txt = m['q_zh'].lower()

    if any(k in kws for k in ['bell-lapadula', 'biba', 'clark-wilson', 'tcb', 'security kernel', 'reference monitor', 'ring 0', 'chinese wall']):
        pattern_groups["資安架構與經典模型歸屬偏差 (BLP / Biba / Clark-Wilson / TCB)"]["items"].append(m)
    elif any(k in kws for k in ['強制存取控制', '自主存取控制', 'dac', 'mac', 'rbac', 'abac']):
        pattern_groups["存取控制模型歸屬偏差 (DAC / MAC / RBAC / ABAC)"]["items"].append(m)
    elif any(k in kws for k in ['polyinstantiation', '多實例化', '推論', '聚合', 'sql injection', 'xss', 'sdlc', '交易完整性']):
        pattern_groups["資料庫與應用程式安全控制偏差 (推論 / 聚合 / 多實例化 / 交易完整性)"]["items"].append(m)
    elif any(k in kws for k in ['生物辨識', 'mfa', 'far', 'frr', 'cer', 'kerberos', 'saml', 'oauth']):
        pattern_groups["身分驗證與生物辨識技術偏差 (Biometrics / MFA / FAR / FRR)"]["items"].append(m)
    elif any(k in kws for k in ['數位鑑識', 'forensic', '證據鏈', 'chain of custody', '揮發順序', 'incident response']):
        pattern_groups["數位鑑識與事件應變流程偏差 (Forensics / Chain of Custody / Volatility)"]["items"].append(m)
    elif any(k in kws for k in ['滲透測試', 'penetration test', 'sast', 'dast', 'fuzzing', '弱點評估', 'soc 1', 'soc 2']):
        pattern_groups["安全評估、滲透測試與軟體檢測偏差 (Pentest / SAST / DAST / Fuzzing)"]["items"].append(m)
    elif any(k in kws for k in ['消磁', 'degauss', '800-88', '資料殘留', '抹除', '淨化']):
        pattern_groups["資產資料銷毀與淨化偏差 (NIST SP 800-88 / 消磁 / 清除 / 抹除)"]["items"].append(m)
    else:
        pattern_groups["其餘跨領域邊界微調項目"]["items"].append(m)

# Generate Markdown Report
report_md = f"""# CISSP 題庫 8 大領域分類精確度全面審查與優化報告

**審查範圍**：全題庫 1,490 題  
**審查標準**：(ISC)² / ISC2 官方 CISSP CBK (Common Body of Knowledge) 8 大知識領域規範  
**審查日期**：2026-08-21  

---

## 📊 一、 全題庫目前分佈統計

| 領域編號與名稱 | 目前收錄題數 | 佔比 (%) | CISSP 官方大綱建議比例 | 狀態評估 |
| :--- | :---: | :---: | :---: | :--- |
| **Domain 1: 安全與風險管理** | 223 | 15.0% | ~15% | ✅ 完美符合比例 |
| **Domain 2: 資產安全** | 77 | 5.2% | ~10% | 建議持續充實 |
| **Domain 3: 安全架構與工程** | 420 | 28.2% | ~13% | 比例偏高（部分模型與驗證題可歸入 D5/D8） |
| **Domain 4: 通訊與網路安全** | 210 | 14.1% | ~13% | ✅ 完美符合比例 |
| **Domain 5: 身分識別與存取管理 (IAM)** | 318 | 21.3% | ~13% | 比例充足（含模型與驗證機制） |
| **Domain 6: 安全評估與測試** | 67 | 4.5% | ~12% | 建議由維運/開發檢測題目精準歸入 |
| **Domain 7: 安全維運** | 105 | 7.0% | ~13% | 良好 |
| **Domain 8: 軟體開發安全** | 70 | 4.7% | ~11% | 建議將資料庫/應用控制題目精準轉入 |
| **全題庫總計** | **1,490** | **100.0%** | **100.0%** | **題庫龐大完整** |

---

## 🔍 二、 7 大典型分類偏差類型與根因剖析

本次透過 CBK 知識本體分析，共識別出 **{len(mismatches)} 題** 具備強烈特徵之跨領域歸屬偏差。主要分為以下 7 大核心類別：

"""

for p_name, p_data in pattern_groups.items():
    if not p_data['items']:
        continue
    report_md += f"""### 📌 {p_name} (共 {len(p_data['items'])} 題)
- **根因分析**：{p_data['desc']}
- **建議統一歸屬**：`{p_data['target']}`
- **代表性題目清單**：

| 題號 | 原分類 | 建議分類 | 核心關鍵字 | 題目預覽 |
| :---: | :---: | :---: | :---: | :--- |
"""
    for itm in p_data['items'][:8]: # show top 8 in markdown
        report_md += f"| **Q#{itm['id']}** | {itm['current_domain'][:8]} | `{itm['suggested_domain'][:8]}` | {', '.join(itm['matched_keywords'])} | {itm['q_zh'][:40]}... |\n"
    
    if len(p_data['items']) > 8:
        report_md += f"| *...* | *共 {len(p_data['items'])} 題* | *...* | *...* | *(其餘 {len(p_data['items']) - 8} 題見完整資料清冊)* |\n"
    report_md += "\n"

report_md += """---

## 🚀 三、 題庫最佳化具體改善方案

### 1. 執行「領域精準重新歸類 (Domain Realignment)」
- 將上述 **210 題** 具備明確技術範疇的題目，批次調整至 CISSP CBK 的正統領域（如：將多實例化/資料庫推論轉入 D8、將經典數學模型 BLP/Biba 轉入 D3、將 DAC/MAC 存取模型轉入 D5、將鑑識證據鏈轉入 D7）。
- **調整後之領域分佈將更加均衡**，各領域的真實掌握度分析（戰績雷達圖）會更加精準！

### 2. 補充「題目領域標籤說明 (Domain Breadcrumbs)」
- 在解析區塊中，除了答案說明，增加一句「📚 領域核心考點：Domain 8 軟體開發安全 > 8.3 應用程式控制」，讓學員在刷題時能清楚理解該觀念在 CISSP 大綱中的定位。

### 3. 持續擴充少數弱勢領域題庫（D2、D6、D8）
- 透過既有的 `C:\\CISSP` 繁體中文教材，持續為 Domain 2 (資產安全 800-88)、Domain 6 (滲透測試與 SOC 報告)、Domain 8 (OWASP 與 DevSecOps) 擴充高質量情境考題。

---
*報告產生工具：CISSP Practice Hub Deep CBK Auditor v2.0*
"""

artifact_path = r"C:\Users\kao19\.gemini\antigravity-ide\brain\ca224734-db5d-48a8-93d1-3f8d57d87051\cissp_domain_classification_audit_report.md"
Path(artifact_path).write_text(report_md, encoding='utf-8')
print("Successfully generated comprehensive audit report artifact!")
