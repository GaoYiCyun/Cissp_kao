# 06｜修正時效審查清單，並把「2024 補充」註記加入解析

## 目標
依 Claude 對 04 的驗收結果，修正 `content/currency_audit.json`，再讓建置流程把註記自動接在相關題目的解析後面。另外，把我們自己出的補充題 Q2015 直接改寫成現行的 FedRAMP 制度。

## 要做的修改

### 1. 修正 `content/currency_audit.json`
1. **引用錯誤**：Q354、664、1155、1156、1224 的 `note_en`／`note_zh`（以及 `issue_*` 中同樣的說法）寫成「SSL 被 RFC 8996 棄用」，這是錯的。改成：
   - SSL 3.0 已由 RFC 7568 宣告棄用
   - TLS 1.0／1.1 已由 RFC 8996 宣告棄用
   - 現行應使用 TLS 1.2 或 1.3
   
   每則仍以「2024 update:」／「2024 補充：」開頭，2–3 句。
2. **刪除不需要註記的項目**：從 `items` 刪掉 id 為 215、278、337、406、417、453 的項目。原因：3DES 只出現在錯誤選項；Q453 的「定期換密碼」本來就是錯誤選項。`reviewed_ids` 不要動。
3. **新增 Q993**：
   - `severity`：`outdated_detail`
   - `topic`：Password policy
   - `book_answer_still_correct`：true（密碼歷史記錄仍是防止重複使用舊密碼的正確設定）
   - 註記重點：NIST SP 800-63B 不建議定期強制更換密碼；只有在疑似外洩時才要求更換；建議檢查新密碼是否出現在已知外洩清單，並搭配 MFA。
4. **刪除 Q2015 的項目**：這題會在第 2 步直接改寫題目，不需要註記。

### 2. 改寫補充題 Q2015（`content/supplemental_2024_questions.json`）
2024 年 OMB M-24-15 以 FedRAMP Board 取代了 JAB，所以題目、選項、解析都**不可以再出現 JAB 或 P-ATO**。
- 保留原本要考的觀念：機構可以重複使用（reuse）雲端服務已有的 FedRAMP 授權資料，但仍須依自己的風險容忍度，自行核發機構層級的 ATO。
- 建議題幹：某機構評估一家已列在 FedRAMP Marketplace、具有 FedRAMP 授權的 SaaS，要處理敏感但未分級（unclassified）的任務資料。問機構的 PRIMARY 責任是什麼。
- 正確答案：審查既有的 FedRAMP 授權資料（安全套件），依機構的風險容忍度核發自己的 ATO。
- 干擾選項（合理但較差）：
  - 重新做一次完整的獨立滲透測試
  - 要求所有資料只存放在機構自有的地端伺服器
  - 請 FedRAMP PMO 代替機構核發 ATO
- `ans` 維持 C（正確答案放在 C）；`topic`、`domain_id`、`id` 不變。
- `references` 只能用 `https://www.fedramp.gov/`。
- 必須符合 `handoff/check_02_new_topics.py` 的所有規則：題幹至少 40 字、只有一個問句、不可用字母指稱選項、正確答案不可明顯最長等。

### 3. 建置流程（`scripts/update_all_stores.py`）
1. 讀取 `content/currency_audit.json`（檔案不存在時視為空）。
2. 對 `note_zh` 不是空字串的項目：
   - 在該題的 `exp`、`detailed_exp` 末尾加上兩個換行和 `note_zh`。
   - 在 `exp_en` 末尾加上兩個換行和 `note_en`。
   - 在 `quality_flags` 加上 `"currency_note_2024"`。
3. 官方題和補充題都要套用；鴻鵠題庫（classic）不套用。
4. 除了上述欄位之外，題目的任何內容都不可改變。
5. 執行 `python scripts/update_all_stores.py` 重建題庫，並確認 `dist_static/` 的題庫檔已同步。

## 不可以做的事
- 只可修改：`content/currency_audit.json`、`content/supplemental_2024_questions.json`（只改 Q2015）、`scripts/update_all_stores.py`，以及重建時產生的題庫檔與 manifest。
- 不可修改前端檔案、驗收腳本、測試，也不可修改官方或鴻鵠題庫的原始檔。
- 暫存檔只能放在 `handoff/work/06/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_06_currency_notes.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python handoff/check_04_currency_audit.py` 與 `python handoff/check_02_new_topics.py` 顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs` 通過

## 完成後
把結果寫到 `handoff/20261008-06-apply-currency-notes.result.md`，內容包括：
- 加上註記的題數
- Q2015 修改前後的對照
- 驗收指令的輸出

## Claude 驗收（2026-10-08）
結論：**通過**。
- 驗收指令：`check_06`、`check_04`、`check_02` 都顯示 ALL CHECKS PASSED；quiz-core 測試 10/10 通過。
- 改動範圍：
  - 26 題的解析末尾加上了「2024 補充」，題目的其他欄位都沒變。
  - 鴻鵠題庫沒有被加註記。
  - `check_05` 回報官方 `questions.json` 有變動，這是本步驟預期中的改動。
- 抽查：
  - Q354：已更正為「SSL 3.0 由 RFC 7568、TLS 1.0／1.1 由 RFC 8996 宣告棄用」。
  - Q993：已加上 NIST SP 800-63B 的註記。
  - Q9：DPF 的註記內容正確。
  - Q2015：已改寫成 FedRAMP Marketplace＋機構自行核發 ATO，答案仍為 C，題目中不再出現 JAB／P-ATO。
