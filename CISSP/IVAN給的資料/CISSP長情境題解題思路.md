# CISSP 長情境邏輯題 — 解題思路指南

> 對應 CISSP 2024 CAT 考試（100–150 題，3 小時）
> 這份指南專門應對「給你一段情境，問你 BEST / MOST / FIRST / LEAST」的題型

---

## 一、CISSP 長題的三大結構

所有 CISSP 情境題幾乎都是以下格式的變體：

```
[情境背景，1-4 句]     ← 描述組織、問題、環境
[關鍵動詞/問法]       ← FIRST / BEST / MOST / LEAST / NOT
[四個選項]             ← 通常 2 個明顯錯、2 個看起來都對
```

**唯一的問題是：你要看穿「情境背後要問的是哪個原則」。**

---

## 二、六個核心解題原則

---

### 原則 1：Think Like a Manager，不要 Think Like a Technician

CISSP 考的是「有 5-10 年經驗的資安管理者」的判斷，不是工程師。

> ❌ 工程師想法：「SQL Injection 就直接修 Code」
> ✅ 管理者想法：「先評估風險和業務衝擊，取得管理層批准，再制定修補計畫」

**應用：** 當你在「修問題」和「評估/報告問題」之間猶豫，選後者。
**應用：** 當你在「技術解法」和「政策/程序解法」之間猶豫，通常選政策層面。

---

### 原則 2：「FIRST」≠「最重要的」，是「流程上第一步」

遇到 "What should be done FIRST?" 或 "What is the FIRST step?"：

```
通用答題框架（優先順序）：
1. 理解/評估 > 2. 分類/辨識 > 3. 計畫/通報 > 4. 實施控制 > 5. 訓練/測試
```

常見陷阱：「修漏洞」、「通知受害者」、「封鎖攻擊者」很誘人，但 FIRST 通常是「先搞清楚發生了什麼」。

> 例：發現系統遭入侵，FIRST 應該做什麼？
> - ❌ 立即關閉系統（破壞揮發性記憶體證據）
> - ❌ 通知受害客戶（還不確定範圍）
> - ✅ 啟動事件回應計畫（IRP），先遏制並保全證據

---

### 原則 3：「BEST」= 最符合管理原則，不是最完整的技術方案

當有多個選項「都對」，選最符合 CISSP 治理哲學的那個。

CISSP 的偏好順序（遇到衝突時參考）：

```
風險管理 > 技術控制
政策/程序 > 工具/產品
預防 > 偵測 > 回應
人員 > 流程 > 技術（人員問題不能只用技術解）
管理層授權 > 個人判斷
```

> 例：要減少員工無意中洩漏機密的風險，BEST 做法是？
> - A. 安裝 DLP 工具
> - B. 加密所有外發郵件
> - C. 實施資安意識訓練計畫   ← 答案
> - D. 禁止使用 USB
> 原因：根本原因是人員不了解，工具治標不治本；CISSP 偏好教育培訓解決人員風險

---

### 原則 4：消去法——先刪掉「範圍過窄」和「邏輯矛盾」的選項

```
刪除原則：
- 只解決部分問題的選項（too narrow）
- 新增風險或不符合安全原則的選項
- 只有技術細節但缺乏治理視角的選項
- 和情境「因果」不符的選項
```

CISSP 選項設計模式：
- 1 個明顯錯誤（太極端或完全偏離）
- 1 個表面合理但邏輯錯誤（考你能不能識破）
- 2 個看起來都對 → 這是真正考你的地方

---

### 原則 5：看到特定關鍵詞，啟動對應框架

| 題目出現的詞 | 你的答題框架 |
|------------|------------|
| FIRST / initial step | 評估 > 計畫 > 執行。先做分析，不要急著行動 |
| MOST cost-effective | 風險轉移（保險）或接受，不是技術控制 |
| Senior management | 他們負責「核准政策」和「承擔風險」，不做技術決策 |
| Compliance / regulatory | 優先滿足法規，不是技術最佳解 |
| LEAST privilege | 最小必要權限，定期審查，與工作職能匹配 |
| Third party / vendor | 合約保護、SLA、右稽核條款、供應鏈風險 |
| Cloud / SaaS | 共同責任模型；Provider 管底層，Customer 管資料和存取 |
| After an incident | 先遏制 → 根本原因分析 → 修復 → 紀錄/匯報 → 改善 |
| Risk | 風險不能被「消除」，只能 Mitigate/Transfer/Accept/Avoid |

---

### 原則 6：「管理層」角色題 — 固定答法

遇到「誰應該做 X？」或「誰要負責 Y？」：

```
高階管理層（Senior Management / Board）：
→ 核准政策、承擔最終風險責任、配置資源

資安長（CISO/CSO）：
→ 制定資安策略、報告給 CEO/董事會、管理整體計畫

資料擁有者（Data Owner）：
→ 決定資料分類和保護等級

IT/技術人員：
→ 實施技術控制，不承擔業務風險決策

稽核員（Auditor）：
→ 獨立評估，不負責修問題
```

> 陷阱：題目說「誰應該決定哪些資料最重要？」
> - ❌ IT 部門（他們不了解業務價值）
> - ❌ 安全分析師（同上）
> - ✅ Data Owner（資料擁有者）= 業務部門管理者

---

## 三、九大常見情境題型 + 思考框架

---

### 型 1：「剛發現安全事件，FIRST 做什麼？」

答題順序：
```
遏制（Containment）→ 保全證據 → 評估範圍 → 通報 → 根本原因 → 修復 → 後續改善
```
陷阱：不要第一步就「關機」（破壞揮發性記憶體證據）或「通知客戶」（先確定範圍）

---

### 型 2：「要保護某個系統/資料，BEST 控制措施是？」

思考路徑：
```
預防性控制 > 偵測性控制 > 矯正性控制
行政控制（政策）→ 技術控制 → 實體控制
```
若題目說「現有工具沒效果」，答案通常是「補充人員訓練」或「加強政策」

---

### 型 3：「要決定保護優先順序，FIRST 要做什麼？」

答：先做 BIA（Business Impact Analysis）或 Risk Assessment
```
BIA → 找關鍵業務功能 → 確定 RTO/RPO → 設計保護/復原方案
```

---

### 型 4：「第三方廠商 / 雲端服務提供商，如何管？」

關鍵概念：
- 責任可以轉移（Transfer），但 accountability（問責）不能轉移
- 合約必須包含：右稽核條款（right to audit）、資料保護要求、SLA
- 雲端共同責任模型：IaaS → 你管 OS 以上；SaaS → 你只管資料和存取

---

### 型 5：「要建立資安計畫，從哪裡開始？」

固定答法：
```
1. 取得高階管理層的支持和授權（最重要的第一步）
2. 進行風險評估
3. 制定政策
4. 實施控制
5. 訓練員工
6. 稽核/監控
```
不管題目問什麼，「沒有管理層支持」就無法推動資安 = FIRST 永遠是取得管理層支持

---

### 型 6：「BCP / DRP 情境，如何決定優先恢復順序？」

```
關鍵指標：
- RTO（Recovery Time Objective）= 系統必須多快恢復
- RPO（Recovery Point Objective）= 能接受損失多少資料
- BIA（Business Impact Analysis）= 告訴你哪個系統最關鍵

順序：最高業務衝擊 + 最短 RTO 的系統，最優先恢復
```

---

### 型 7：「要評估風險，流程是？」

```
識別資產 → 識別威脅 → 識別弱點 → 計算風險（可能性 × 衝擊）
→ 選擇回應（Accept/Mitigate/Transfer/Avoid）→ 實施控制 → 監控殘餘風險
```
陷阱：有人問「如何消除所有風險？」→ 不可能，只能管理到可接受的殘餘風險

---

### 型 8：「存取控制情境，哪個模型最合適？」

| 情境關鍵詞 | 對應模型 |
|----------|---------|
| 政府機密、必須嚴格強制 | MAC（Mandatory Access Control） |
| 使用者自行決定分享 | DAC（Discretionary Access Control） |
| 依工作職位決定權限 | RBAC（Role-Based Access Control） |
| 考量時間、地點、部門等多條件 | ABAC（Attribute-Based Access Control） |

---

### 型 9：「密碼學 / 金鑰管理情境」

```
速度需求高（大量資料加密）→ Symmetric（AES）
金鑰安全交換 / 數位簽章 → Asymmetric（RSA/ECC）
同時要速度又要安全交換 → Hybrid（TLS 的做法）
不可否認性（Non-repudiation）→ 數位簽章（私鑰簽、公鑰驗）
```

---

## 四、實際題目拆解範例（取自題庫）

---

**範例 1（長情境 + BEST）**

情境：
"A board-level committee reviews the effectiveness of the organization's security program by comparing internal security processes and infrastructure with external insights, then directs improvements. In a small company, this oversight role is performed by the CEO or CISO. Which option BEST describes what this committee/oversight role is doing?"

- A. 將內部資安流程與外部洞見比較，以引導資安改善（治理）
- B. 辨識並優先修特定漏洞（風險管理）
- C. 為系統撰寫詳細技術操作步驟（程序）
- D. 強化網路防護，但不做策略檢視

拆解：
- 關鍵詞：「board-level」「comparing internal + external」「directs improvements」
- 這是「治理（Governance）」行為，不是技術操作
- B 太技術性、C 太低層、D 只是技術工具
- 答案：A — Security Governance 的定義

---

**範例 2（密碼學情境 + MOST appropriate impact）**

情境：
"A security team selects a hashing algorithm for message integrity. Researchers later find the algorithm is weak against collision attacks (attackers can find two different inputs that hash to the same value). What is the MOST appropriate impact for applications that depend on collision resistance?"

- A. 攻擊者可能製造不同訊息，卻通過完整性驗證，破壞完整性保證
- B. 攻擊者可以不用私鑰就直接解密
- C. 攻擊者可以解密通訊，因為雜湊函式被用於加密
- D. 攻擊者能計算出公鑰相對應的私鑰

拆解：
- Collision 攻擊 = 找到兩個不同輸入有相同 hash
- hash 用於 integrity 驗證，不用於加解密
- B/C/D 都說「加解密問題」→ hash 根本不做加解密 → 全部刪除
- 答案：A

---

**範例 3（新技術導入 + 情境判斷）**

情境：
"A data center is moving to a model where new server instances are created with approved configurations. Existing instances are never modified in place; old instances are retired after new ones run. Which immutable deployment concept BEST matches this approach?"

- A. 在同一伺服器上透過復原二進位檔來滾動
- B. 建立並部署使用核准設定的執行個體；汰換舊有個體
- C. 立即對正在作業系統套用修補程式
- D. 仰賴操作人員進行設定變更

拆解：
- 關鍵詞：「never modified in place」「retire old」→ 這是 Immutable Infrastructure 概念
- A = 就地修改（違反 immutable）
- C = 就地打補丁（違反 immutable）
- D = 手動操作（違反自動化）
- 答案：B — 完全符合不可變部署的定義

---

## 五、考場上的解題步驟

```
遇到長情境題：

第 1 步：先讀最後一句（問的是什麼、關鍵動詞是 FIRST/BEST/MOST）
第 2 步：帶著「問題框架」再讀情境（只找和問題相關的線索）
第 3 步：識別情境關鍵詞 → 匹配第二節的對應框架
第 4 步：先刪掉 2 個明顯錯的選項
第 5 步：剩下 2 個用「管理者思維」選更符合 CISSP 哲學的
第 6 步：若不確定，選「更廣泛/更高層次」的那個
```

最後手段（完全不確定時）：
- 避開「技術細節」選項，選「政策/流程/人員」的那個
- 避開「立即行動」，選「先評估/計畫」的那個
- 避開「過於絕對」的說法（always, never, eliminate all risk）
