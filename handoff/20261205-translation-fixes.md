# 套用翻譯修正（10 月審核 major＋minor、殘留詞、Q952）

## 目標
把 Claude 已逐筆複核過的中文翻譯修正，套用到題庫，讓網站顯示修正後的中文。

## 背景與證據
- 10 月用 Gemini 逐題審核官方題庫（`handoff/18-review/`），但修正從來沒有套用。Claude 這次重新整理、複核了所有還在題庫裡的問題，也補上 Gemini 漏抓的殘留詞和 Q952。
- 修正清單：`handoff/work/20261205-translation-fixes.json`。這是一個陣列，每筆是 `{id, field, current, replacement, source}`。
  - `field` 是 `q`、`a`～`d`、`exp`、`opt_a_exp`～`opt_d_exp` 其中之一。
  - `current` 是目前 `questions.json` 中該題該欄位、只出現一次的子字串。
  - 同一欄位有多筆時，**照陣列順序依序套用**。Claude 已模擬套用過一次，每一筆都能命中。
- 題庫的中文來自好幾層（翻譯檔、`official_bank_overrides.json` 的 `zh_fixes`、rewrites、figure text fixes、scenarios、currency notes、`precision_reviews.json`），逐層回寫原始檔容易出錯。所以這次改成在建置的最後一步，統一套用一層替換。

## 要做的修改
1. 新增 `content/translation_fixes.json`，內容與 `handoff/work/20261205-translation-fixes.json` 相同。直接複製即可，不要改內容。
2. 修改 `scripts/update_all_stores.py`：
   - 在 `build()` 裡、`apply_reviews(...)` 之後（也就是 `if apply_precision:` 區塊內，`return` 之前），新增呼叫 `apply_translation_fixes(questions)`。
   - `apply_translation_fixes`：讀 `content/translation_fixes.json`（檔案不存在就直接跳過），依陣列順序處理每一筆。
     - 找到 `id` 對應的題目；`text = q[field]`。
     - `text.count(current)` 必須剛好等於 1。如果不是 1，就把這筆記進錯誤清單。**所有筆都檢查完後，只要錯誤清單不是空的，就 `raise SystemExit`，並印出每筆失敗的 `id`、`field`、`source` 和命中次數**，讓建置失敗，不可以默默略過。
     - 替換：`q[field] = text.replace(current, replacement, 1)`。
     - `field == "exp"` 時，`detailed_exp` 也要做同樣的替換。`detailed_exp` 跟 `exp` 原本相同時，直接設成新的 `exp`；不同時，對 `detailed_exp` 做同一個替換，命中次數不是 1 就略過，不算錯。
     - 有被修改的題目要重新計算 `content_hash = digest(q)`，並在 `quality_flags` 加上 `translation_reviewed_2026`（不要重複加），然後重新排序。
   - `--check` 模式也要能正常通過，也就是重建後結果要和寫入的檔案一致。
3. 執行 `python scripts/update_all_stores.py` 重新建置。

允許修改的檔案：
- `content/translation_fixes.json`（新增）
- `scripts/update_all_stores.py`
- 建置腳本產生的輸出：`questions.json`、`bank-manifest.json`、`review-data.json`、`content/*report.json`，以及 `dist_static/` 底下由腳本產生的檔案
- 結果檔 `handoff/20261205-translation-fixes.result.md`

## 不可以做的事
- 不可以修改修正清單的內容，也不可以自行增加或改寫翻譯。覺得某筆有問題時，照樣套用，並寫進結果檔的「待確認」。
- 不可以改任何題目的答案（`ans`）、英文欄位、`domain`。
- 不可以修改前端檔案（`script.js`、`quiz-core.js`、`index.html`、`styles.css`）或 `tests/`。
- 不可以刪除檔案；不可以 git commit、push、reset、checkout。

## 驗收條件
- [ ] `python scripts/update_all_stores.py` 成功，沒有任何筆失敗。
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0。
- [ ] 跟修改前的 `questions.json` 比對：所有題目的 `ans`、`*_en`、`domain_id` 都沒有變；中文有變動的只限修正清單中出現的 `id`。
- [ ] 抽查：Q952 的 `a` 是 `氣隙（實體隔離）按鈕`，`q` 裡沒有「物理安全」；Q295 的 `q` 裡沒有「已被竄改」。
- [ ] 故意把清單中某一筆的 `current` 改錯（只在暫存複本上測，測完還原），建置會失敗並印出該筆。
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 全部通過。
- [ ] `python -m unittest discover -s tests` 全部通過（如果 CI 是用其他指令跑 Python 測試，就照 `.github/workflows/static-check.yml` 的指令跑）。

## 完成後
寫 `handoff/20261205-translation-fixes.result.md`：
- 改了哪些檔案。
- 套用了幾筆、影響幾題。
- 每個驗收指令的實際輸出。
- 待確認的項目。

## Claude 驗收（2026-12-05）：通過（需 fix1）
- 用修正清單獨立重播一次，跟建置結果比對：中文欄位 0 筆不符，`ans`、英文欄位、domain 都沒有變。共 2855 筆，影響 1049 題。
- 抽查 Q952、Q295、Q982、Q139、Q212，結果正確。
- `test_precision_review` 失敗，原因是 baseline 建置沒有套用翻譯修正 → 寫成 fix1。
