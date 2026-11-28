# 10｜官方題本中文在地化（大陸用語、翻譯腔 → 台灣繁體中文）

## 目標
官方題本與補充題的中文，大約有 597 題含有大陸用語或翻譯腔。例如 Q308「Jake 被告知他的網路存在層 3 的問題」「TCP 和 UDP 協議」「通過硬體發送」。

這次要逐題改成台灣考生習慣的說法，只改中文措辭，**題意、答案、英文都不可以改變**。

## 依據
- 用語對照表與判斷原則：`handoff/10-zh-tw-glossary.md`，務必先完整讀過。
- Claude 掃描的統計（官方題本 1300 題）：數據 468 次、用戶 275、通過 196、信息 164、訪問 151、協議 124、文件 107、算法 68、程序 52、層 N 14、存在…問題 12。

## 要修改的檔案（中文欄位才可以改）
1. `content/official_practice_tests_3rd_translated.json`：`q_zh`、`a_zh`、`b_zh`、`c_zh`、`d_zh`、`exp_zh`
2. `content/official_bank_overrides.json`：`zh_fixes` 中的中文值、`scenarios[].zh`
3. `content/official_bank_rewrites.json`：`q_zh`、`a_zh`、`b_zh`、`c_zh`、`d_zh`、`exp_zh`
4. `content/supplemental_2024_questions.json`：`q`、`a`、`b`、`c`、`d`、`exp`、`opt_x_exp`
5. `content/currency_audit.json`：`note_zh`、`issue_zh`
6. `content/official_bank_figure_text_fixes.json`：`q`

**做法**：
- 依題號分批處理，每批最多 150 題。這次會分成數次執行，每次的提示詞會指定題號範圍。每批都要逐題讀過再修改。
- 不可以用寫程式的方式整批取代字詞。可以用程式找出候選位置，但每一處都要依上下文判斷，再逐處改寫。
- 用 Python 讀寫 JSON，`encoding="utf-8"`、`ensure_ascii=False`、`indent` 與原檔相同。不可以改動檔案中其他欄位的內容或順序。
- 每批完成後，把改動的「題號、欄位、改前、改後」逐條附加到 `handoff/work/10/changes.jsonl`。
- 最後執行 `python scripts/update_all_stores.py` 重建。

## 不可以做的事
- 不可修改任何英文欄位、答案、選項順序、`id`、領域、圖片、題組欄位。
- 不可以改變題意。不確定的地方保留原文，寫進結果檔的「待確認」。
- 不可修改鴻鵠題庫（`classic_honghu_questions.json`）、程式碼、測試、驗收腳本。
- 暫存檔只能放在 `handoff/work/10/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_10_localization.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python scripts/update_all_stores.py --check` 通過
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過

## 完成後
寫 `handoff/20261008-10-zh-tw-localization.result.md`，內容包括：
- 各批處理的題號範圍
- 修改的題數與處數
- 主要用語改前改後的次數對照
- 待確認事項
