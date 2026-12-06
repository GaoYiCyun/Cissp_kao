# 20 fix1：新增 100 題複核問題修正結果報告

## 摘要
- 執行日期：`2026-12-06`
- 修正範圍：`content/reddit_2026/batch_06.json`～`batch_15.json`（ID `2026151`–`2026250`，共 `100` 題）、`content/reddit_2026/sources.json`（僅新增 `9` 筆實查 HTTPS 來源，未更動既有 `sources` 與 `discussions`）、`content/reddit_2026/batch_reviews.json`（重算第 1～15 批 `content_sha256`、更新第 6～15 批 `notes` 與 `registry_extension_note`），以及 `python scripts/update_all_stores.py` 產出與同步之檔案。
- 未異動項目：第 1～5 批（`batch_01.json`～`batch_05.json`）、所有題目的 `ans`／`id`／`domain_id`／`task_id`、`tests/`、`scripts/`、前端檔案及 `handoff/20261206-20-review/` 皆未修改。
- Part A 全面改善（全部 100 題）：
  - 逐題重寫誘答選項，使每題至少 2 個錯誤選項為實務常見但具明確技術／治理缺陷之做法，並移除所有稻草人與誇張錯誤；同步更新對應 `why` 與中英文一致表述。
  - 消除錯誤選項中的所有禁用絕對語氣（中文 `只要／一律／永遠／完全／絕不／徹底／唯一／零秒`：`0` 筆；英文 `always／never／only／completely`：`0` 筆）。
  - 平衡中英文選項長度：正確選項長度 ÷ 錯誤選項平均長度全數落在 `0.75～1.25` 區間（中文 `0.795～1.188`，平均 `0.987`；英文 `0.868～1.200`，平均 `1.011`），且最長／最短排名分布接近均勻（中文嚴格最長 `18`／最短 `27`；英文嚴格最長 `30`／最短 `27`）。
  - 消除題幹關鍵字僅出現在正解的線索，並維持 A／B／C／D 答案位置各 `25` 題不變。
- Part B 逐筆複核處理（共 `171` 筆，含 `49` 筆 major、`122` 筆 minor）：
  - `已修改`：`154` 筆
  - `已修改但改法不同`：`17` 筆（皆已實際開啟官方原文核對章節或配合 Part A 無絕對語／非稻草人規範調整改法）
  - `不成立`：`0` 筆
- 額外原文核實修正（3 筆）：檢閱官方 PDF／HTML 原文時一併修正 `2026158`（NIST SP 800-34 Rev.1 `Plan Maintenance` 為 `Section 3.6` 非 `3.7`）、`2026213`（NIST SP 800-63C-4 `Section 5` 實為 Subscriber-Controlled Wallets，改引 `Section 3.2` 與 `Section 3.8.3`）、`2026227`（NIST SP 800-53A Rev.5 持續監測 ISCM 在 `Section 2.1` 非 `2.4`）。

---

## 一、驗收命令與實際輸出

### 1. `python scripts/update_all_stores.py --check`（結束碼 `0`）
```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
All output files match. (Check mode passed)
```

### 2. `python -m unittest tests.test_reddit_bank tests.test_original_bank tests.test_update_all_stores tests.test_precision_review`（結束碼 `0`）
```text
...........................
----------------------------------------------------------------------
Ran 27 tests in 2.220s

OK
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
reddit-2026 checked: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
```

### 3. `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`（結束碼 `0`）
```text
ℹ tests 36
ℹ suites 0
ℹ pass 36
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 155.6458
```

---

## 二、100 題自動化檢核程式與輸出

### 檢核程式
```python
import json, re
from collections import Counter
from pathlib import Path

ZH_ABS = ["只要", "一律", "永遠", "完全", "絕不", "徹底", "唯一", "零秒"]
EN_ABS = re.compile(r"\b(always|never|only|completely)\b", re.I)

items = []
for b in range(6, 16):
    items.extend(json.loads(Path(f"content/reddit_2026/batch_{b:02d}.json").read_text(encoding="utf-8")))

zh_out, en_out, zh_ratios, en_ratios = [], [], [], []
zh_long = zh_short = en_long = en_short = 0
zh_abs_hits, en_abs_hits = [], []
ans_dist = Counter()

for it in items:
    ai = "ABCD".index(it["ans"])
    ans_dist[it["ans"]] += 1
    zl = [len(o["zh"]) for o in it["options"]]
    el = [len(o["en"]) for o in it["options"]]
    zr = zl[ai] / (sum(zl[i] for i in range(4) if i != ai) / 3)
    er = el[ai] / (sum(el[i] for i in range(4) if i != ai) / 3)
    zh_ratios.append(zr); en_ratios.append(er)
    if not (0.75 <= zr <= 1.25): zh_out.append((it["id"], round(zr, 3)))
    if not (0.75 <= er <= 1.25): en_out.append((it["id"], round(er, 3)))
    if zl[ai] > max(zl[i] for i in range(4) if i != ai): zh_long += 1
    if zl[ai] < min(zl[i] for i in range(4) if i != ai): zh_short += 1
    if el[ai] > max(el[i] for i in range(4) if i != ai): en_long += 1
    if el[ai] < min(el[i] for i in range(4) if i != ai): en_short += 1
    for i, o in enumerate(it["options"]):
        if i == ai: continue
        for w in ZH_ABS:
            if w in o["zh"]: zh_abs_hits.append((it["id"], i, w))
        for m in EN_ABS.finditer(o["en"]):
            en_abs_hits.append((it["id"], i, m.group(0)))

print(f"Total checked: {len(items)} (IDs {items[0]['id']}..{items[-1]['id']})")
print(f"ZH length ratio outside [0.75, 1.25]: {len(zh_out)} {zh_out}")
print(f"ZH ratio min/mean/max: {min(zh_ratios):.3f} / {sum(zh_ratios)/len(zh_ratios):.3f} / {max(zh_ratios):.3f} (strictly longest={zh_long}, strictly shortest={zh_short})")
print(f"EN length ratio outside [0.75, 1.25]: {len(en_out)} {en_out}")
print(f"EN ratio min/mean/max: {min(en_ratios):.3f} / {sum(en_ratios)/len(en_ratios):.3f} / {max(en_ratios):.3f} (strictly longest={en_long}, strictly shortest={en_short})")
print(f"ZH distractor absolute-word hits: {len(zh_abs_hits)} {zh_abs_hits}")
print(f"EN distractor absolute-word hits: {len(en_abs_hits)} {en_abs_hits}")
print(f"A/B/C/D distribution: {dict(sorted(ans_dist.items()))}")
```

### 實際輸出
```text
Total checked: 100 (IDs 2026151..2026250)
ZH length ratio outside [0.75, 1.25]: 0 []
ZH ratio min/mean/max: 0.795 / 0.987 / 1.188 (strictly longest=18, strictly shortest=27)
EN length ratio outside [0.75, 1.25]: 0 []
EN ratio min/mean/max: 0.868 / 1.011 / 1.200 (strictly longest=30, strictly shortest=27)
ZH distractor absolute-word hits: 0 []
EN distractor absolute-word hits: 0 []
A/B/C/D distribution: {'A': 25, 'B': 25, 'C': 25, 'D': 25}
```

---

## 三、新增至 `content/reddit_2026/sources.json` 的來源（共 9 筆）

所有網址皆經實際線上連線驗證可正常開啟並核對原文目錄與章節內容（既有 `sources` 與 `discussions` 條目維持原狀未修改）：

| Key | 標題 | 驗證網址（HTTPS） | 引用題號 |
|---|---|---|---|
| `risk_mgmt` | NIST SP 800-39: Managing Information Security Risk: Organization, Mission, and Information System View | `https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-39.pdf` | `2026162`, `2026164`, `2026167` |
| `sp800_60` | NIST SP 800-60 Vol. 1 Rev. 1: Guide for Mapping Types of Information and Information Systems to Security Categories | `https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-60v1r1.pdf` | `2026169` |
| `rfc6066` | IETF RFC 6066: Transport Layer Security (TLS) Extensions: Extension Definitions | `https://www.rfc-editor.org/rfc/rfc6066.html` | `2026181` |
| `rfc7633` | IETF RFC 7633: X.509v3 Transport Layer Security (TLS) Feature Extension | `https://www.rfc-editor.org/rfc/rfc7633.html` | `2026181` |
| `rfc4033` | IETF RFC 4033: DNS Security Introduction and Requirements | `https://www.rfc-editor.org/rfc/rfc4033.html` | `2026192` |
| `rfc7858` | IETF RFC 7858: Specification for DNS over Transport Layer Security (TLS) | `https://www.rfc-editor.org/rfc/rfc7858.html` | `2026192` |
| `rfc8484` | IETF RFC 8484: DNS Queries over HTTPS (DoH) | `https://www.rfc-editor.org/rfc/rfc8484.html` | `2026192` |
| `ms_krbtgt` | Microsoft Learn: Active Directory Forest Recovery - Reset the krbtgt password | `https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/forest-recovery-guide/ad-forest-recovery-reset-the-krbtgt-password` | `2026207` |
| `aicpa_soc` | AICPA & CIMA: System and Organization Controls (SOC) Suite of Services | `https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services` | `2026216` |

> 註：實查 `aicpa-cima.com` 時，舊路徑 `/topic/audit-assurance/system-and-organization-controls-soc-suite-of-services` 回傳 HTTP 200 但頁面本文為「Page can't be found」，因此改採實際可開啟且含完整 SOC 2 與 Trust Services Criteria 說明的官方頁面 `/resources/landing/system-and-organization-controls-soc-suite-of-services`。

---

## 四、複核結果逐筆處理明細（共 171 筆）

### 1. `findings-06-07.json`（25 筆：major 1、minor 24）

| # | ID | Severity | Field | 處理方式 | 說明 |
|---:|---:|---|---|---|---|
| 1 | 2026151 | minor | `q` | 已修改 | 中英題幹改為「顧問最應如何處理／what should the consultant do」，與選項動作型態一致。 |
| 2 | 2026151 | minor | `options[0].zh` | 已修改 | 改為「提交刪除該弱點的報告完成驗收…」，與英文 redacted report omitting the flaw 一致。 |
| 3 | 2026151 | minor | `exp_en` | 已修改 | 補上 `or a supervisor's instruction`，與中文「商業利益或上級指示」對齊。 |
| 4 | 2026155 | minor | `exp_en` | 已修改 | 句末補上高風險情形下依 GDPR 第 34 條通知當事人的說明，與中文一致。 |
| 5 | 2026156 | minor | `references` | 已修改 | 查核 SP 800-86 原文改為 `Section 2.3`（與法務互動）及 `Section 3.1`；SP 800-53 移除 IR-4(11) 改引 `IR-4 and AU-9`。 |
| 6 | 2026157 | minor | `references` | 已修改 | `controls` 節述改為 `PL-1 and SC-1: policy and procedures (supporting governance documentation)`，避免過度宣稱其定義標準分層。 |
| 7 | 2026158 | minor | `options[1].zh` | 已修改 | 改為「未檢視其他既有核心系統的資源需求與相依性」，並與英文 `without reviewing resource needs or dependencies` 同步。 |
| 8 | 2026158 | minor | `exp_en` | 已修改 | 英文補上 `maximum tolerable downtime`、中文補上「相依性」，雙語一致；同時查核 SP 800-34 Rev.1 原文將 `references` 的 `Plan Maintenance` 由 3.7 修正為 `Section 3.6`。 |
| 9 | 2026159 | minor | `options[0].zh` | 已修改 | 改為自然流暢中文「就其擅自決定目的之該項處理，代管商被視為資料控制者並須負相應法律責任」。 |
| 10 | 2026160 | minor | `options[2].zh` | 已修改但改法不同 | 已對齊英文 `contract clause`（「在資料分享契約中加入禁止接收者反推身分的條款」），但依 Part A 移除禁用絕對詞「完全」，改為「視同匿名化資料」。 |
| 11 | 2026161 | minor | `q` | 已修改 | 「最直接根除」改為「最能直接處理」，與英文 `most directly addresses` 語氣一致。 |
| 12 | 2026162 | minor | `exp` | 已修改 | 開頭「殘餘風險」統一改為「剩餘風險」。 |
| 13 | 2026162 | minor | `references` | 已修改 | 實查 SP 800-30 Rev.1 改引 `Section 2.1 and Section 3.2`，並新增引用實查之 SP 800-39（`risk_mgmt`）`Section 3.3: Responding to Risk`。 |
| 14 | 2026163 | minor | `references` | 已修改 | 實查 SP 800-30 Rev.1 改引 `Section 2.3 (2.3.2): quantitative vs. qualitative assessment approaches`，並於中英解析註明 SLE／ALE 屬業界通用簡化量化模型。 |
| 15 | 2026164 | minor | `references` | 已修改 | SP 800-30 改引 `Section 2.1`，並新增引用實查之 SP 800-39（`risk_mgmt`）`Section 3.3: Responding to Risk`。 |
| 16 | 2026166 | minor | `q` | 已修改 | 「四方供應商曝露」改為台灣自然說法「第四方供應商曝露」。 |
| 17 | 2026166 | minor | `references` | 已修改 | 實查 SP 800-161 Rev.1 upd1 目錄，改引 `Section 2.2 and Appendix A (SR-3, SR-6)`。 |
| 18 | 2026167 | minor | `references` | 已修改但改法不同 | 實查 SP 800-161 Rev.1 upd1 PDF 目錄發現 `Appendix F` 確須改為 `Appendix A (SR-6)`，且原引用之 `Section 3.3` 實為 C-SCRM 訓練與意識，故改引 `Section 2.2 and Appendix A (SR-6)`，並加引 SP 800-39（`risk_mgmt`）`Section 3.4: Monitoring Risk`（原文第 56 頁明列第三方供應商所有權變更之再評估）。 |
| 19 | 2026167 | minor | `q` | 已修改 | 「被跨國財團收購」改為「被外國財團收購」，對齊 `foreign conglomerate`。 |
| 20 | 2026167 | minor | `options[0].zh` | 已修改 | 「盡職調查報告」依術語表改為「應盡調查報告」。 |
| 21 | 2026168 | minor | `exp_en` | 已修改 | 補上 `reduced simulated and real phishing click rates` 與 `shorter mean time to report`，與中文完全對齊。 |
| 22 | 2026169 | major | `exp` | 已修改 | 修正中英解析，明確說明資料彙總可使敏感度高於任何單一來源（即超出單純取最高等級之高水位原則結果），並引用 SP 800-60 Vol.1 Rev.1 §4.4.2.1。 |
| 23 | 2026169 | minor | `options[0].zh` | 已修改但改法不同 | 已對齊英文 `regardless of actual content`（「不論其彙整的實際內容與商業影響為何」），但依 Part A 移除禁用絕對詞「一律」，改以「均須」表述。 |
| 24 | 2026169 | minor | `references` | 已修改 | 移除不相關的 `pii`（SP 800-122），並新增實查之 `sp800_60`（NIST SP 800-60 Vol.1 Rev.1 `Section 4.4.2.1: Aggregation`）。 |
| 25 | 2026170 | minor | `q` | 已修改 | 「一批滿四點九年的特定專案郵件」改為「一批已保存 4.9 年的特定專案郵件」。 |

### 2. `findings-08-09.json`（37 筆：major 14、minor 23）

| # | ID | Severity | Field | 處理方式 | 說明 |
|---:|---:|---|---|---|---|
| 1 | 2026171 | major | `references` | 已修改但改法不同 | 實查 `NIST.SP.800-88r2.pdf` 目錄確認 Rev.2 仍有 Section 2.4（決策因素），而 Clear／Purge／Destroy 方法、SSD 過度配置區限制與 IEEE 2883 參照位於 `Section 3.1 (3.1.1-3.1.3)`，淨化保證位於 `Section 4.5`，故精準改引 `Section 3.1 (3.1.1-3.1.3 ...)` 與 `Section 4.5`。 |
| 2 | 2026171 | minor | `exp` | 已修改 | 於 `exp_en` 補上 `(e.g., media-native secure erase or Cryptographic Erase where its preconditions are met)`，與中文一致。 |
| 3 | 2026172 | major | `references` | 已修改 | 實查 SP 800-88 Rev.2 確認後改引 `Section 3.2.2: Applicability of CE (referencing ISO/IEC 27040: no sensitive data previously stored in plaintext since last sanitization)`。 |
| 4 | 2026172 | major | `options` | 已修改 | 全面移除三個誘答的絕對措辭，並將 `options[2]` 改為具誘答力之「未保留金鑰銷毀稽核紀錄與淨化證明書」，同步改寫 `[0]`、`[3]` 與 `why`。 |
| 5 | 2026173 | major | `q` | 已修改 | 於 `q_en` 補上 `without unreasonably undermining privacy or operations`，與中文限制條件一致。 |
| 6 | 2026173 | major | `options[2].en` | 已修改 | 精簡中英正解、刪除「配合受控雲端存取政策」之周全性與長度線索，平衡四選項長度。 |
| 7 | 2026173 | major | `options` | 已修改 | 移除明文 FTP 稻草人，將 `options[1]` 改為具實務誘答力之「出口部署 TLS 解密檢查代理」，並同步重寫 `why` 說明對本機加密壓縮檔之盲區。 |
| 8 | 2026173 | minor | `options[0].zh` | 已修改 | 改為「提高出口網路型 DLP 的特徵規則更新頻率，不額外增加端點檢查或出口存取管制」，與英文一致。 |
| 9 | 2026174 | major | `q` | 已修改 | 刪除中英題幹中洩題的 Data Steward 職責描述，改問最符合資料管理員核心職責之任務。 |
| 10 | 2026174 | major | `options` | 已修改 | 移除「獨自／跳過」等違規線索，將三個誘答全數改為具高度混淆度之 Data Owner（核准存取與分級）與 Data Custodian（底層 RAID／OS 修補、每日加密備份與 ACL 技術變更）職責。 |
| 11 | 2026174 | minor | `references` | 已修改但改法不同 | 移除無關的 `PM-2` 並改引實查之 `PM-23: Data Governance Body`；因查核 SP 800-53 Rev.5 後確認 `PM-24` 為美國聯邦電腦資料比對審查委員會（Data Integrity Board），與一般企業 Data Steward 較遠，故不引入 `PM-24` 而保留 `AC-2` 營運存取管理與 GDPR 第 5 條。 |
| 12 | 2026175 | minor | `q` | 已修改 | 改為「大幅縮小須納入支付卡安全稽核範圍的系統」。 |
| 13 | 2026175 | minor | `references` | 已修改 | `pii`（SP 800-122）節述改為 `Section 4.3: security controls protecting PII confidentiality`，不再過度宣稱涵蓋權杖金庫隔離。 |
| 14 | 2026176 | major | `options` | 已修改 | 移除「刪除整個雲端組織帳號」等荒謬誘答，將 `options[0]` 改為 CMK 刪鑰與快照迷思、`options[3]` 改為「專案結束未即時撤銷開發團隊 IAM 權限與金鑰」，大幅提升鑑別力。 |
| 15 | 2026176 | minor | `options[2].zh` | 已修改 | 刪除多餘的「離職」字眼並與英文 `Contract testers from performance testing...` 完全對齊。 |
| 16 | 2026177 | minor | `q_en` | 已修改 | 補上 `write research data it has read directly to`，與中文一致。 |
| 17 | 2026177 | minor | `references` | 已修改 | 同步於 `2026177`、`2026178`、`2026179` 三題移除無直接支撐的 `sys_eng`（SP 800-160 Vol.1 Rev.1）引用，保留對應 SP 800-53 控制項。 |
| 18 | 2026180 | major | `options` | 已修改 | 刪除 Base64 存資料庫等荒謬選項，三個誘答全數改為實務常見但欠缺硬體防竄改歸零之做法（Linux 密碼短語＋SELinux、M-of-N 加密隨身碟離線重組、離線伺服器＋全磁碟加密＋門禁機櫃）。 |
| 19 | 2026180 | minor | `options[1].zh` | 已修改但改法不同 | 修正「限制 root 讀取」反義誤譯為「僅限 root 讀取」，同時依 Part A 升級為「加密分割區，搭配 SELinux 限制」，英文改寫為 `root-restricted encrypted volume under SELinux` 以避免禁用詞 `only`。 |
| 20 | 2026180 | minor | `q_en` | 已修改 | 補上 `offline Root CA`，與中文「離線根憑證機構」一致。 |
| 21 | 2026181 | major | `options[2].why` | 已修改 | 修正中英正解、`why` 與 `exp`，明確認定須搭配 Must-Staple（RFC 7633）或等效強制撤銷政策使缺少裝訂回應時硬失效，方能阻止阻斷式軟失效繞過，且中英解析一致。 |
| 22 | 2026181 | major | `options` | 已修改 | 移除關閉撤銷檢查、未簽章 HTTP 回應等稻草人，改為具鑑別力的「直連 CA 硬失效策略」、「每次下載完整 CRL＋軟失效」與「企業內部 OCSP 快取代理＋預設軟失效」。 |
| 23 | 2026181 | minor | `references` | 已修改 | 實查原文後將 `tls_bcp`（RFC 9325）改引 `Section 7.5`，並於 `sources.json` 新增實查之 `rfc6066`（§8）與 `rfc7633`（§3–4）一併引用。 |
| 24 | 2026182 | minor | `exp` | 已修改 | 中英解析精準區分 RFC 8446 移除靜態 RSA 金鑰傳輸，而 RFC 9325（BCP 195）係建議不應協商（SHOULD NOT negotiate）。 |
| 25 | 2026183 | major | `options` | 已修改 | 移除全部荒謬與絕對語誘答，三個誘答改為公鑰加密誤用、HSM 私鑰存放迷思與寄件電郵／Subject-SAN 比對迷思，同步對齊中英與 `why`。 |
| 26 | 2026184 | minor | `options[0].zh` | 已修改 | 改為「將 HMAC-SHA256 更換為 HMAC-SHA512」，與英文對齊。 |
| 27 | 2026184 | minor | `references` | 已修改 | 移除未涵蓋常數時間比對之 `keymgmt`（SP 800-57），保留 `SC-13` 與 `SA-8`。 |
| 28 | 2026185 | major | `options` | 已修改 | 移除「根本不會／直接連雲端／永遠禁止」等絕對與稻草人誘答，改為夜間低負載主動掃描＋人工核准立即重開機、雲端端點代理推播韌體與隔離維持預設組態不加固。 |
| 29 | 2026186 | major | `options` | 已修改 | 移除三個絕對化錯誤誘答，改為常見責任界線混淆（雲端商修補客體 OS、雲端商應主動封鎖 `0.0.0.0/0` 安全群組、Hypervisor 由雙方共管）。 |
| 30 | 2026186 | minor | `q` | 已修改 | 「誤開 `0.0.0.0/0` 存取埠」依術語表改為「安全群組誤對 `0.0.0.0/0` 開放連接埠」。 |
| 31 | 2026186 | minor | `options[1].zh` | 已修改但改法不同 | `options[1]` 依 #29 整體替換為安全群組責任誘答，原「資料保密性」已刪除；另全面清查 100 題確保 confidentiality 統一譯為「機密性」。 |
| 32 | 2026188 | minor | `options[1].zh` | 已修改 | 中英正解修正為「平時管內無水、須火警偵測與灑水頭熔斷兩項條件才會噴水的預動式（Pre-Action）灑水系統」，修正「雙重偵測觸發」語病並平衡長度。 |
| 33 | 2026188 | minor | `options[2].zh` | 已修改 | 移除已被題幹排除的二氧化碳選項，替換為具高度鑑別力之乾管式（Dry-Pipe）灑水系統誘答。 |
| 34 | 2026188 | minor | `references` | 已修改 | 移除不相關的 `egress`（29 CFR 1910.36），保留 `PE-13` 與 `PE-13(1)-(2)`。 |
| 35 | 2026189 | major | `options` | 已修改 | 移除「一律」與取消所有失效模式等稻草人，改為全棟失效保密＋破玻璃開關、全棟失效安全＋金庫外門加裝 UPS、中央保全室遠端手動切換。 |
| 36 | 2026190 | major | `options` | 已修改但改法不同 | 移除第 7 層／Wi-Fi 稻草人，改為「支援傳輸模式而非站對站通道」等協定屬性混淆選項；英文採 `supports transport mode rather than site-to-site tunnels` 以避免禁用詞 `only`。 |
| 37 | 2026190 | minor | `q` | 已修改 | 「透過公網」改為台灣用語「透過網際網路」。 |

### 3. `findings-10-11.json`（30 筆：major 4、minor 26）

| # | ID | Severity | Field | 處理方式 | 說明 |
|---:|---:|---|---|---|---|
| 1 | 2026191 | minor | `options[2].zh` | 已修改但改法不同 | 未沿用原防毒掃描稻草人，依 Part A 整體改寫為具誘答力之「通道模式支援 IKEv2 動態金鑰協商，傳輸模式須手動維護靜態金鑰」，且中英完全一致。 |
| 2 | 2026192 | major | `references` | 已修改 | 實查原文後將 `dnssec`（RFC 9364）改引 `Section 1`，並新增實查之 `rfc4033`（§4）、`rfc7858`（§1、§3）與 `rfc8484`（§1、§8）一併引用。 |
| 3 | 2026192 | major | `options[2].why` | 已修改 | 刪除不實的 RFC 9364 引述，改為精確引用 RFC 4033 第 4 節、DoT（RFC 7858）與 DoH（RFC 8484），並統一使用「查詢機密性」。 |
| 4 | 2026193 | minor | `q` | 已修改 | 「作為原生中繼」修正為「作為中繼連接埠的原生 VLAN（Native VLAN）」。 |
| 5 | 2026193 | minor | `exp` | 已修改 | 中文補上「；最高敏感度的邊界仍可能需要實體隔離。」，英文補上 `or bypassed through VLAN hopping and misconfiguration`，雙語一致。 |
| 6 | 2026196 | major | `options[1].zh` | 已修改但改法不同 | 修正「12 位元／24 位元」誤譯為「12 個字元／24 個字元」，並依 Part A 將「張貼茶水間」稻草人升級為實務常見之「每季統一輪換更新，維持 WPA2-Personal 架構」。 |
| 7 | 2026196 | minor | `options[3].zh` | 已修改 | 口語「搭」修正為「搭配」。 |
| 8 | 2026197 | minor | `references` | 已修改 | 實查 SP 800-207 原文目錄，改引 `Section 2.1 (Tenets 3, 4, and 5) and Section 3: Logical Components of Zero Trust Architecture (PE/PA/PEP)`。 |
| 9 | 2026198 | minor | `exp` | 已修改 | 「宿主機防火牆」改為台灣用語「主機型防火牆」，並於英文解析補上 `(via host-based firewalls, SDN policy, or service-mesh authorization)`。 |
| 10 | 2026198 | minor | `references` | 已修改 | 移除無關之 `SC-7(13)`，改引實查確認的 `SC-7(5): Deny by Default; SC-7(21): Isolation of System Components`。 |
| 11 | 2026199 | minor | `exp` | 已修改 | 「雙向加密」修正為「雙向驗證加密」，並刪除中文多出之「抗釣魚」以與英文一致。 |
| 12 | 2026199 | minor | `options[3].why` | 已修改 | 「雙向加密」同步修正為「雙向驗證加密」。 |
| 13 | 2026200 | minor | `references` | 已修改 | 移除 RFC 9325 第 4 節，改引實查之 `tls13`（RFC 8446）`Section 4.3.2 (CertificateRequest) and Section 4.4.2: client certificate authentication`。 |
| 14 | 2026200 | minor | `exp` | 已修改 | 英文解析補上 `short-lived workload certificates`，與中文對齊。 |
| 15 | 2026201 | major | `options` | 已修改但改法不同 | 移除全部「永遠／一律／徹底」絕對詞，採納審查者「HA 備援＋營運自行決定失效開放」誘答方向但以「預設採失效開放」取代禁用詞「一律」，其餘兩誘答亦改為四小時換機合約與旁路 IDS。 |
| 16 | 2026201 | minor | `exp` | 已修改 | 「冗餘」依術語表改為「備援」。 |
| 17 | 2026202 | minor | `options[0].why` | 已修改 | SASE 誤譯「雲端安全邊緣」修正為「安全存取服務邊緣（SASE）」。 |
| 18 | 2026202 | minor | `options[0].en` | 已修改 | 精簡正解英文並平衡四選項長度，消除英文長度線索。 |
| 19 | 2026203 | minor | `options[1].zh` | 已修改 | 移除英文未提及之「最高機密」，與英文對齊並平衡長度。 |
| 20 | 2026203 | minor | `options[0].why` | 已修改 | 刪除題幹未提及之「跨院」，改為「無法集中強制執行動態班表、裝置狀態與隱私政策規則」。 |
| 21 | 2026204 | minor | `options[1].en` | 已修改 | 改為 `legitimate owners`，與中文「合法擁有者」完全一致。 |
| 22 | 2026205 | minor | `q_en` | 已修改 | 改為 `A new single-page application (SPA)`，與中文一致。 |
| 23 | 2026205 | minor | `exp` | 已修改 | 移除不精確的 `confused deputy`，改為「權杖替換（token substitution）冒充登入」，與英文一致。 |
| 24 | 2026206 | minor | `q` | 已修改 | 題幹改為「票證時效／驗證器無效相關錯誤（`KRB_AP_ERR_SKEW`）」，且 `options[1]` 同步加入時間相關誘答（TGT 預設有效期過短），消除時間關鍵字線索。 |
| 25 | 2026206 | minor | `options[3].why` | 已修改 | 改為「Kerberos 同時支援 IPv4 與 IPv6，驗證失敗的根因在於 NTP 時間同步組態未對齊。」直接回應選項主張。 |
| 26 | 2026207 | minor | `references` | 已修改 | 於 `sources.json` 新增實查之 Microsoft Learn 官方文件 `ms_krbtgt`（`ad-forest-recovery-reset-the-krbtgt-password`）並引用「密碼歷史為 2、須間隔至少 10 小時重設兩次」。 |
| 27 | 2026208 | major | `references` | 已修改 | 實查 `SP 800-63B-4` 原文確認後，改引 `Section 3.2.5 (3.2.5.2): Phishing Resistance and Verifier Name Binding`。 |
| 28 | 2026210 | minor | `references` | 已修改 | 修正節述為 `AC-6(1), AC-6(2), AC-6(5): least privilege and privileged accounts; AC-2(6): Dynamic Privilege Management`。 |
| 29 | 2026210 | minor | `options[0].why` | 已修改 | 改為「讓工程師平時不具常駐高權限」。 |
| 30 | 2026210 | minor | `exp` | 已修改 | 英文解析補上 `and Just-Enough-Access (JEA)`，與中文一致。 |

### 4. `findings-12-13.json`（46 筆：major 25、minor 21）

| # | ID | Severity | Field | 處理方式 | 說明 |
|---:|---:|---|---|---|---|
| 1 | 2026211 | major | `options` | 已修改 | 全面移除絕對詞，三個誘答改為「HR 離職自動停用目錄帳號與 SSO」「API 閘道速率限制與每日告警」「64 字元加密靜態金鑰但沿用個人核發」。 |
| 2 | 2026211 | minor | `options[1].zh` | 已修改 | 改為通順完整句「將服務憑證納入非人身分清冊並指定團隊負責人，與個人帳號脫鉤並實施短效輪替」。 |
| 3 | 2026211 | minor | `exp_en` | 已修改 | 中文補「定期重新認證」、英文補 `and abrupt disablement can also break services`，雙語要點完全對等。 |
| 4 | 2026212 | major | `options` | 已修改但改法不同 | 移除「同步歸零／唯一合法／完全無法進入」等荒謬誘答，採納 MFA 單一因素誘答（英文改為 `because biometrics are one MFA factor` 以避免禁用詞 `only`），並重寫 CER 校準迷思與 FRR／FAR 方向反置誘答。 |
| 5 | 2026212 | minor | `q` | 已修改 | 錯字「數位授權員工」修正為「數名授權員工」。 |
| 6 | 2026212 | minor | `options[1].zh` | 已修改但改法不同 | 刪除誤譯「唯一合法」及禁用詞「唯一」「絕不」，重寫為「高機密系統應將營運門檻固定校準於 CER」之實務迷思誘答。 |
| 7 | 2026212 | minor | `options[2].zh` | 已修改 | 移除過度誇張的「完全無法進入」，改為「使合法員工遭門禁阻擋而冒充者更難通過驗證」，與英文強度一致。 |
| 8 | 2026212 | minor | `references` | 已修改 | 實查 `SP 800-63B-4` 原文確認生物辨識為 `Section 3.2.3 (3.2.3.1): Use of Biometrics and Biometric Accuracy`，並加註 FMR／FNMR 術語對應。 |
| 9 | 2026213 | major | `options` | 已修改 | 移除匿名管理等荒謬選項，三個誘答改為全面放棄 SSO 退回本機密碼、延長工作階段至 30 天、改接單一自建內部 IdP 同樣停用緊急路徑。 |
| 10 | 2026213 | minor | `q` | 已修改 | `q_en` 改為 `data-center emergency maintenance systems`，與中文「機房緊急維護系統」一致。 |
| 11 | 2026213 | minor | `exp` | 已修改但改法不同 | 依建議改以 `NIST SP 800-53 CP-2` 與 `AC-2(2)` 作為可用性韌性與緊急帳號主依據，同時實查 `SP 800-63C-4` 原文將原先錯誤的 Section 5（實為錢包章節）更正為 `Section 3.2 (IdP/RP roles)` 與 `Section 3.8.3 (Alternative Authentication Processes at the RP)`，於解析與 `references` 同步反映。 |
| 12 | 2026214 | major | `options` | 已修改 | 移除荒謬誘答，改為「每季存取複核（偵測而非預防）」「大額匯款加硬體金鑰 MFA（驗證身分但不防衝突角色）」「SIEM 事後關聯告警（事後偵測）」。 |
| 13 | 2026214 | minor | `references` | 已修改 | 移除不精確的 `AC-2(7)`，改引 `AC-5: Separation of Duties; AC-2(1): Automated System Account Management`。 |
| 14 | 2026215 | major | `options` | 已修改 | 題幹「改善組合」改為「改善措施」（英文 `control measure`）消除關鍵字洩題；三個誘答改為 4K CCTV 每日抽查、禁止尾隨標語＋即時刷卡串流告警、感應卡加 PIN 碼但維持單一平開門。 |
| 15 | 2026215 | minor | `q` | 已修改 | 中英題幹末句同步改為「尾隨／捎帶（Tailgating/Piggybacking）」，與解析定義完全一致。 |
| 16 | 2026216 | major | `options` | 已修改 | 移除絕對語與商標稻草人，改為 Type I 涵蓋十二個月迷思、SOC 1 vs. SOC 2 混淆與「接受 Type I 並補交管理階層橋接信函（Bridge Letter）」。 |
| 17 | 2026216 | minor | `options[3].why` | 已修改 | 「信託服務準則」統一改為台灣通用譯名「信任服務準則」。 |
| 18 | 2026216 | minor | `references` | 已修改 | 於 `sources.json` 新增實查之 AICPA 官方頁面 `aicpa_soc` 並引用 SOC 2 Type 1／Type 2 與信任服務準則；SP 800-53A 節述改回一般控制實作與運作有效性評估。 |
| 19 | 2026217 | major | `options` | 已修改 | 移除偷偷測試／群組按讚等荒謬選項，改為依既有 MSA 先測隔日補簽、先做電話社交工程暫緩 DDoS、先做非破壞外部掃描暫緩 DoS 與社工。 |
| 20 | 2026217 | minor | `options[0].en` | 已修改 | `Halt` 改為 `Do not start testing until...`，與中文「暫緩啟動」一致。 |
| 21 | 2026217 | minor | `references` | 已修改 | 實查 `SP 800-115` PDF 目錄確認後，改引 `Section 6.5 (Assessment Plan Development), Section 6.6 (Legal Considerations), and Appendix B (Rules of Engagement Template)`。 |
| 22 | 2026218 | major | `options` | 已修改但改法不同 | 移除所有絕對詞，三個誘答改為掃描與滲測定位反置、工具與人員執行無實質差異（英文避開禁用詞 `only` 改採 `The main difference is tool versus consultant execution`）、年度滲測後暫停全年自動掃描。 |
| 23 | 2026218 | minor | `references` | 已修改 | 實查 SP 800-115 改引 `Section 4.3 (Vulnerability Scanning) and Section 5.2 (Penetration Testing)`。 |
| 24 | 2026219 | major | `options` | 已修改 | 移除荒謬誘答，改為全 TCP/UDP 連接埠深度掃描、暫放主機防火牆讓非認證掃描存取、增購第二家非認證掃描器交叉比對。 |
| 25 | 2026219 | minor | `options[0].why` | 已修改 | 「外露埠」依術語表改為「外露連接埠」。 |
| 26 | 2026220 | major | `options` | 已修改 | 移除沉默兩週／公開 PoC 等極端選項，改為完整記錄證據並於每週例行會議匯報、測試顧問自行在正式機套用臨時修補、先擴大橫向內網再統一通報。 |
| 27 | 2026220 | minor | `references` | 已修改 | 實查 SP 800-115 PDF 確認第 7.1 節涵蓋重大發現協調通報，改引 `Section 6.5 (Assessment Plan Development), Section 7.1 (Coordination: informing leadership of critical findings), and Appendix B (Rules of Engagement Template)`。 |
| 28 | 2026221 | major | `options` | 已修改 | 移除荒謬誘答，改為 >90% 覆蓋即留待上線監控、陳述句覆蓋門檻提至 100% 即可涵蓋拒絕分支、擴充正向合法角色整合測試取代分支覆蓋。 |
| 29 | 2026222 | major | `options` | 已修改 | 移除隱藏檔／關日誌／寄說明信等荒謬誘答，改為統一 UTC 時區＋本機日誌存取稽核、深夜批次壓縮備份＋統一時區、本機每週雜湊簽章＋每月人工校時。 |
| 30 | 2026223 | major | `exp_en` | 已修改 | 修正語意錯誤為 `consumes much of a limited window on reconnaissance`。 |
| 31 | 2026223 | major | `options` | 已修改 | 移除荒謬誘答，三個誘答改為五天純黑箱測試、未認證自動化 DAST 掃描、五天自動化 SAST 靜態掃描。 |
| 32 | 2026223 | minor | `references` | 已修改 | 實查 SP 800-115 改引 `Section 2.4 (2.4.1-2.4.2): Testing viewpoints (external/internal, overt/covert); gray-box reflects standard industry taxonomy`。 |
| 33 | 2026223 | minor | `exp_en` | 已修改 | 英文解析補上 `or white-box with code review`，與中文對齊。 |
| 34 | 2026224 | major | `options` | 已修改 | 移除荒謬誘答，改為基礎設施每秒資源取樣告警、前端 HTTPS 首頁／前端憑證／TCP 連接埠每分鐘探測、客服投訴量即時儀表板自動派單。 |
| 35 | 2026225 | major | `options` | 已修改 | 移除全部絕對語，三個誘答改為離線隔離使 CVSS 基礎分數自動調降、列入 KEV 即代表 CVSS 基礎分升逾 9.0、離線測試設備弱點可免排入修補追蹤。 |
| 36 | 2026225 | minor | `options[1].zh` | 已修改 | 補上漏字「未納入曝露面」，並將「公網」改為「面向網際網路」。 |
| 37 | 2026226 | major | `options[3].en` | 已修改 | 精簡中英正解為「先以權威系統紀錄驗證完整申請母體，再由稽核人員獨立抽樣進行檢核」／`Validate the full population from system records first, then draw an independent auditor sample`，比對開通紀錄細節移入 `why` 與 `exp`。 |
| 38 | 2026226 | major | `options` | 已修改 | 移除荒謬誘答，將 `options[2]` 改為「接受這 20 份樣本但另行訪談申請人交叉確認核准」，提升誘答力。 |
| 39 | 2026226 | minor | `options[3].why` | 已修改 | 刪除將母體完整性歸因給 NIST SP 800-53A 的過度連結。 |
| 40 | 2026227 | major | `options` | 已修改 | 移除荒謬誘答，改為外部稽核改每季沿用抽樣、維運人員月底手動匯出對照、增加 CAB 事前簽核層級但維持年審；另查核 SP 800-53A 原文將 `references` 修正為 `Section 2.1`。 |
| 41 | 2026228 | major | `options` | 已修改 | 移除斷電自動格式化等荒謬誘答，改為作業系統正常關機再做硬碟映像、維持連網觀察數日再採證、先做硬碟唯讀映像再擷取記憶體（順序顛倒）。 |
| 42 | 2026228 | minor | `exp` | 已修改 | 「暫存路由表」改為對應 RFC 3227 原文之「執行中程序、網路連線、路由表與 ARP 快取」。 |
| 43 | 2026229 | major | `options` | 已修改 | 移除荒謬誘答，三個誘答改為維持連網等鑑識專家四小時、立即斷電還原重灌、立即連網執行防毒全掃與自動清除。 |
| 44 | 2026229 | minor | `q_en` | 已修改 | 改為 `making hundreds of SMB infection attempts per second against dozens of plant-control and shared file servers`，與中文精準一致。 |
| 45 | 2026230 | major | `options` | 已修改 | 移除所有絕對語，將 `options[3]` 改為具實務誘答力之「改從一週前早於後門植入時間的備份還原確認無隱藏排程即上線」，並同步升級 `[0]`、`[2]`。 |
| 46 | 2026230 | minor | `q_en` | 已修改 | 補上 `Two hours after the incident, under pressure from business leadership`，與中文一致。 |

### 5. `findings-14-15.json`（33 筆：major 5、minor 28）

| # | ID | Severity | Field | 處理方式 | 說明 |
|---:|---:|---|---|---|---|
| 1 | 2026231 | minor | `q` | 已修改 | 「異常埠掃描行為」依術語表改為「異常連接埠掃描行為」。 |
| 2 | 2026231 | minor | `references` | 已修改 | 實查 SP 800-61 Rev.3 原文確認後，改引 `DE.AE-02 to DE.AE-08, RS.AN-03/RS.AN-08 (analysis and scoping), and RS.MI-01 (containment)`。 |
| 3 | 2026232 | minor | `references` | 已修改但改法不同 | 實查 `NIST SP 800-92` PDF 第 6 頁目錄確認 `Section 3.3` 實為 Syslog 集中日誌軟體，SIEM 軟體位於 **`Section 3.4`**（`Security Information and Event Management Software`），日誌分析與優先排序在 `Section 5.2 (5.2.2)`，故據實修正為 `Section 3.4` 與 `Section 5.2 (5.2.2)`。 |
| 4 | 2026233 | minor | `options[1].zh` | 已修改 | 口語「搭」改為「搭配」，並補譯「合格代理人」與英文 `qualified backup` 一致。 |
| 5 | 2026233 | minor | `references` | 已修改 | 刪除無直接關聯之 `PS-2` 與 `PL-4`，保留 `AC-5: Separation of Duties`。 |
| 6 | 2026234 | minor | `exp` | 已修改 | 「關閉受影響非必要埠」改為「關閉受影響的非必要連接埠」。 |
| 7 | 2026235 | minor | `options[2].en` | 已修改 | 英文補上 `plus a long-term fix`，與中文「規劃長期修復方案」對齊。 |
| 8 | 2026235 | minor | `exp` | 已修改 | 改為「更新系統組態基準與組態管理資料庫（CMDB）」，區分基準與 CMDB；英文同步更新。 |
| 9 | 2026235 | minor | `references` | 已修改 | 實查 SP 800-128 目錄改引 `Section 3.3 (3.3.2): Controlling Configuration Change`，並將 `options[2].why` 與 `exp` 標示為 `組態控制委員會（CCB／CAB）`。 |
| 10 | 2026236 | major | `q` | 已修改 | 中英題幹與解析同步將「標準變更」改為「一般變更（Normal Change）」，解決與 ITIL 標準變更定義之矛盾；另於 `options[3]` 以「降級為標準變更繞過 CAB」作為高誘答力干擾項。 |
| 11 | 2026236 | minor | `options[0].zh` | 已修改 | 「衝擊分析」補上「安全衝擊分析」，與英文 `security-impact analysis` 一致。 |
| 12 | 2026236 | minor | `references` | 已修改 | 實查 SP 800-128 目錄改引 `Section 3.3 (3.3.2-3.3.3): Controlling configuration changes, security impact analysis, testing, and backout planning`。 |
| 13 | 2026237 | major | `q` | 已修改 | 中英題幹同步補上「且必須在主要機房整棟毀損（如火災或區域性災害）時仍能達成／`even if the entire primary building is lost`」，使同機房 HA 叢集明確不符合要求。 |
| 14 | 2026237 | minor | `options[3].zh` | 已修改 | 移除中英正解複述題幹之「15 分鐘」「4 小時」數字提示，改為近即時異地複製與定期演練容錯切換。 |
| 15 | 2026237 | minor | `references` | 已修改 | 實查 SP 800-34 Rev.1 改引 `Section 3.4.2 and Section 3.4.3: Backup Methods and Offsite Storage, and Alternate Sites (cold, warm, hot)`。 |
| 16 | 2026237 | minor | `q` | 已修改 | 刪除多餘「技術」，改為「復原時間目標（RTO）」。 |
| 17 | 2026238 | minor | `options[3].zh` | 已修改但改法不同 | 因 `fix1` Part A 禁用英文絕對詞 `always`，故移除 `options[3].en` 中的 `always`（改為 `Differential runs faster daily with less storage`），未於中文加「總是」，同時達成中英對齊與 0 禁用絕對詞。 |
| 18 | 2026238 | minor | `options[1].zh` | 已修改 | 於三個錯誤選項 `[0]`、`[2]`、`[3]` 中英同步補上中間日備份損毀影響之錯誤敘述，消除僅正解回應題幹第二問的線索。 |
| 19 | 2026238 | minor | `references` | 已修改 | 實查 SP 800-34 Rev.1 改引 `Section 3.4.2: Backup Methods and Offsite Storage`。 |
| 20 | 2026239 | minor | `references` | 已修改 | 移除不符之 `CP-9(8)`，改引 `CP-9`, `CP-9(1)`, `CP-9(3)`, `CP-6` 及 SP 800-34 Rev.1 `Section 3.4.2`。 |
| 21 | 2026239 | minor | `exp` | 已修改 | 「離線空氣隔離副本」改為「離線或實體隔離（air-gapped）副本」，並於中文補上「並使用抗網路釣魚的 MFA」對齊英文。 |
| 22 | 2026239 | minor | `q` | 已修改 | 刪除容易誤讀為 synchronous replication 的「同步」，改為「寫入機房內連網的網路附加儲存（NAS）」。 |
| 23 | 2026240 | minor | `references` | 已修改 | 實查 SP 800-34 Rev.1 改引 `Section 4.4 (Reconstitution Phase) and Section 3.5 (Plan Testing, Training, and Exercises)`。 |
| 24 | 2026243 | minor | `references` | 已修改 | `controls` 新增直接對應之 `SA-3(2): Use of Live or Operational Data`。 |
| 25 | 2026244 | major | `options[2].zh` | 已修改 | 精簡中英正解字數並平衡四選項長度，消除正解過長與列舉最多措施之線索。 |
| 26 | 2026245 | minor | `options[3].zh` | 已修改 | 刪除中英正解複述題幹之「直接與傳遞相依」關鍵詞，改為記錄各軟體元件與對應版本資訊。 |
| 27 | 2026245 | minor | `references` | 已修改 | 實查 NIST SP 800-218（SSDF）改引 `PS.3.2 and PW.4.1`。 |
| 28 | 2026246 | major | `options[1].zh` | 已修改 | 精簡中英正解至參數化查詢核心概念並平衡長度，最小權限與允許清單留於解析補充。 |
| 29 | 2026247 | minor | `q` | 已修改 | 中英題幹改為「設為 `SameSite=None`／`set with SameSite=None`」，補齊現代瀏覽器預設 `SameSite=Lax` 下情境合理性。 |
| 30 | 2026247 | minor | `options[2].zh` | 已修改 | 「同步反 CSRF 權杖」改為「不可預測的反 CSRF 權杖（同步器權杖模式）」。 |
| 31 | 2026248 | minor | `options[0].zh` | 已修改 | 中文補上「與最小權限角色」，對齊英文 `least privilege`。 |
| 32 | 2026249 | minor | `options[3].zh` | 已修改 | `options[3].zh` 與 `options[3].why` 同步將 TDE 誤譯「靜態磁碟加密」修正為「透明資料加密（TDE）」。 |
| 33 | 2026250 | minor | `options[0].zh` | 已修改 | 刪除中文多餘之「英文」，改為「的警語」，與英文對齊。 |

---

## 五、修改檔案清單

- 題庫內容與中繼檔（皆在規格允許清單內）：
  - `content/reddit_2026/batch_06.json`～`content/reddit_2026/batch_15.json`
  - `content/reddit_2026/sources.json`（僅新增 9 筆 `sources`）
  - `content/reddit_2026/batch_reviews.json`
- 建置與同步產物（由 `python scripts/update_all_stores.py` 產出）：
  - `questions-reddit-2026.json`、`bank-manifest-reddit-2026.json`、`review-data-reddit-2026.json`
  - `dist_static/questions-reddit-2026.json`、`dist_static/bank-manifest-reddit-2026.json`、`dist_static/review-data-reddit-2026.json`
- 本結果報告：`handoff/20261206-20-reddit-expansion-fix1.result.md`
