# 18 官方題庫翻譯逐題審核（只產審核結果，不改題庫）

## 目標
逐題比對一個批次檔裡每一題的中文和英文原文，找出所有會影響考生理解的翻譯問題，並提出**可以直接套用的精確修正**。你這一輪只寫審核結果檔，**不修改任何題庫檔案**；每一筆修正都會由 Claude 逐筆複核後才套用，所以寧可精確，也不要大量改寫。

## 輸入
- 批次檔：`handoff/18-review/batches/batch-NNN.json`（執行指令會告訴你是哪一批）。每題有 `id`、`ans`（正確答案字母）、`fields`。
- `fields` 的鍵：`q`（題幹）、`a`～`d`（選項）、`exp`（解析），這幾個欄位都有 `en`、`zh`；`opt_a_exp`～`opt_d_exp`（各選項的說明）只有 `zh`，是原本就用中文撰寫的。
- 用語標準：`handoff/10-zh-tw-glossary.md`，**開始前先完整讀一遍**。

## 輸出
寫入 `handoff/18-review/findings/batch-NNN.findings.json`（NNN 和批次檔相同），格式如下：

```json
{
  "batch": 7,
  "reviewer": "gemini",
  "items": [
    {"id": 151, "verdict": "ok", "issues": []},
    {"id": 152, "verdict": "major", "issues": [
      {"field": "q", "type": "negation", "severity": "major",
       "current": "下列哪一項是最佳的控制措施？",
       "replacement": "下列哪一項「不是」適當的控制措施？",
       "reason": "英文是 Which is NOT an appropriate control，中文遺漏否定"}
    ]}
  ]
}
```

規則：
1. **批次裡的每一題都要有一筆**，`id` 順序和批次檔相同；沒有問題就寫 `"verdict": "ok", "issues": []`。不可以略過任何題目。
2. `verdict` 是該題最嚴重的 `severity`；沒有 issue 就是 `ok`。
3. `field` 必須是該題 `fields` 裡有的鍵。
4. **`current` 必須是該欄位 `zh` 內容中、原封不動且只出現一次的子字串**（包含全形標點）。只截取需要改的最小片段，但要長到在該欄位中只出現一次，通常是半句到一句。
5. `replacement` 是用來取代 `current` 的新文字，套用後整句必須通順，標點符號用全形。
6. `reason` 用繁體中文，60 字以內，要具體指出英文原文的關鍵字。
7. 同一欄位有多處問題時，分成多筆 issue，而且各筆的 `current` 不可以重疊。

### severity 判定
- **major**（會讓考生選錯或誤解）：
  - `meaning`：語意翻錯
  - `negation`：遺漏或顛倒否定詞、限定詞，例如 NOT、EXCEPT、LEAST、BEST、FIRST、MOST、PRIMARY、MAIN，或是 FIRST 和 BEST 互換
  - `omission`：漏譯了影響作答的條件、數字、主詞或限定範圍
  - `distinction`：兩個選項的中文變得一樣或幾乎一樣，但英文有區別
  - `answer_mismatch`：中文解析跟 `ans` 或英文解析指向不同答案，或 `opt_x_exp` 說錯了選項的對錯
  - `term_error`：術語譯錯，導致概念改變，例如把 authentication 譯成「授權」
- **minor**（不影響作答，但不專業）：
  - `mainland_term`：對照表中「一定要改」的大陸用語
  - `terminology`：與對照表「固定 CISSP 術語」不一致
  - `fluency`：明顯的翻譯腔或不通順
  - `untranslated`：該翻譯卻留了英文（產品名、協定、縮寫、指令、標準編號保留英文是**正確的**，不算）

### 補充用語（對照表沒有列到，但同樣要回報）
- 大陸用語 → 台灣用語（`mainland_term`）：知識產權→智慧財產權、概率→機率、篡改→竄改、審計／審計員→稽核／稽核人員、服務提供商→服務供應商、借記卡→金融簽帳卡、風險水平→風險等級（「水平」作程度解時改成「水準」或「等級」）、計算資源→運算資源、創建→建立、質量→品質、反饋→回饋、項目（project）→專案、在線→線上、數字（digital）→數位、網關→閘道、端口→連接埠、緩存→快取、宏→巨集、拷貝→複製、文檔→文件、操作系統→作業系統、數據庫→資料庫、源代碼→原始碼、互聯網→網際網路、局域網→區域網路、芯片→晶片、內存→記憶體、硬盤→硬碟、打印→列印。
- 固定術語（`terminology`）：due diligence＝應盡調查（不是「應盡職責」）、Copyright／Copyright Act＝著作權／著作權法（不是「版權」）、trade secret＝營業秘密、preponderance of the evidence＝優勢證據、beyond a reasonable doubt＝排除合理懷疑、STRIDE 的 Tampering＝竄改、Spoofing＝偽冒、agreement＝協議。
- **媒體淨化術語（NIST SP 800-88，Claude 已裁定，必須照用）**：sanitization＝淨化、clearing／clear＝清除、purging／purge＝清洗、destruction／destroy＝銷毀、erasing／erase＝抹除、degaussing＝消磁、declassification＝解除機密等級、remanence＝資料殘留。**不可以**使用「淨除」「消毒」「去磁」「擦除」。同一題同時出現 clear 和 purge 時，必須分別譯成「清除」和「清洗」，否則就是 `distinction`（major）。
- **美國政府機密等級（Claude 已裁定）**：Top Secret＝最高機密、Secret＝機密、Confidential＝秘密、Unclassified＝非機密（不是「未分類」）、Sensitive But Unclassified＝敏感但非機密。中文的高低順序（機密高於秘密）和英文一致，不可以顛倒。commercial（商業）分級中的 confidential 仍然譯成「機密」，private 譯成「私密」或「隱私」，依上下文判斷。
- 同一題裡同一個英文術語必須用同一個中文譯名；不一致時，以對照表為準，回報不一致的那幾處。

### 徹底度要求
試審時，Claude 在 25 題中找到約 20 處 minor 問題，但前一版審核只回報了 5 處。**每一題都要逐詞檢查**：對照表「一定要改」的詞、上面的補充用語、固定術語，以及法律名稱、證據標準等專有譯名，有出現就要回報，不可以只挑幾個代表性的問題。漏報比多報更嚴重，但不要把正確的說法硬改成另一種說法。

### 不要回報的情況
- 英文原文本身的事實錯誤或答案爭議：這是來源問題，不是翻譯問題。若你很確定，最多在該題加一筆 `"field":"q","type":"source_note","severity":"minor"`，`current` 和 `replacement` 都填 `""`，並在 `reason` 說明。
- 純粹的用字偏好：意思正確、說法也自然，只是你會換個寫法的，不要回報。
- 人名、產品名、縮寫的英文保留。
- 「下列何者」和「以下哪一項」這種同義寫法。

## 範例（依目前題庫實際內容）
- 題 348：`exp` 的 zh 中有「帶寬」，應回報 `{"field":"exp","type":"mainland_term","severity":"minor","current":"<包含帶寬的那半句原文>","replacement":"<同半句改成頻寬>","reason":"bandwidth 台灣用語為頻寬"}`。
- 題 1：英文 `What control can she put in place`，中文「她可以採取什麼控制措施」，意思正確 → 不回報。

## 不可以做的事
- 只能寫入 `handoff/18-review/findings/batch-NNN.findings.json` 一個檔案。不可以修改批次檔、題庫、`content/` 或任何其他檔案，也不可以刪除檔案。
- 不可以執行 git commit、push、reset、checkout。
- 不可以寫程式自動產生審核結果，例如用關鍵字比對就判 ok；每一題都要由你實際閱讀中英文後判斷。

## 驗收（完成後自己先跑）
`python -I -X utf8 handoff/check_18_findings.py NNN` 結束碼要為 0。這支腳本會檢查：涵蓋率、欄位合法性，以及 `current` 是否在 zh 中原封不動且只出現一次。不通過就修正結果檔再跑，直到通過為止。
