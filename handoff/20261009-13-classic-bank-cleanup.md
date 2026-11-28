# 13｜鴻鵠題庫中文清理（錯字、漏翻、大陸用語）

## 背景
鴻鵠題庫（`content/classic_honghu_questions.json`，1319 題）是 8/27 以前就有的資料，裡面有以下問題，共影響 76 題：
- **「演演算法」錯字 183 處**：更早之前把「算法」整批取代成「演算法」時，連原本就寫對的「演算法」也被取代，變成「演演算法」。應改為「演算法」。
- **Q1108 的 `exp` 是整段英文**："A Privacy gap analysis is about identifying gaps…"，沒有翻譯。
- **大陸用語**：「代碼」9 處、服務水準／等級「協定」4 處（SLA 應為「協議」）、「訪問」3 處、「用戶」3 處、「數據」3 處。

## 要做的修改（只改 `content/classic_honghu_questions.json`）
1. 修正上述問題，用語依 `handoff/10-zh-tw-glossary.md`。
   - 只可修改中文欄位：`q`、`a`、`b`、`c`、`d`、`exp`、`detailed_exp`、`opt_a_exp`～`opt_d_exp`。
   - 每一處都要依上下文判斷，不可以整檔批次取代。修改「演演」時，請確認改完後是「演算法」，而不是只把「演」刪掉一個後造成其他錯字。
2. **Q1108**：把 `exp` 翻譯成台灣繁體中文，可以參考同一題的 `detailed_exp` 與逐項解析。翻譯不可以改變原本的意思。
3. 用 Python 讀寫 JSON（`encoding="utf-8"`、`ensure_ascii=False`），縮排與原檔相同，不可以改動其他欄位或題目順序。
4. 每一處修改記錄到 `handoff/work/13/changes.jsonl`，格式為 `{"id":..., "field":..., "before":..., "after":...}`。
5. 執行 `python scripts/update_all_stores.py`。

## 不可以做的事
- 不可修改英文欄位、答案、`id`、`domain`、`content_status`、`quality_flags`。
- 不可修改官方題本、補充題、模擬題、程式碼、測試、驗收腳本。
- 暫存檔只能放在 `handoff/work/13/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_13_classic.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python scripts/update_all_stores.py --check` 通過
