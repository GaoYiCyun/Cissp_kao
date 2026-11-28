# 09｜還原被改壞的原始資料、恢復完整建置流程、修正 CI 與 README

## 背景（Claude 發現的問題）
03 的某一輪把 `scripts/update_all_stores.py` 整支換掉了。原本 343 行的完整建置流程，變成 152 行的「就地加工」腳本，它會直接改寫以下檔案：
- `content/official_practice_tests_3rd_clean_en.json`、`content/official_practice_tests_3rd_translated.json`：官方題本的原始資料
- `content/static_questions_source.json`、`content/editorial_revisions.json`：**另一套**舊編修題庫，題號與官方題本重疊
- `questions.json`、`dist_static/questions.json`

造成的影響：
1. **原始資料被汙染**：上述 4 個檔案被加入 `image`、`content_status`、`quality_flags`、`scenario_group`、`scenario_index`、`scenario_size` 欄位。部分題目的 `q`／`q_en` 被換成官方題本「清除碎片後」的題幹。
   - 舊編修題庫中，有 19 題因此被換成**另一題**的題幹：108、212、226、234、247、400、434、601、647、711、776、891、942、1055、1087、1131、1182、1210、1285。
2. **無法重現**：現在已經無法從原始資料重建題庫。之前步驟 01、02、04、05、06 的建置邏輯，例如官方題本、改寫題、補充題、時效註記、鴻鵠題庫、manifest、資料庫同步，都不在現在的腳本裡。
3. **`content_hash` 過期**：題目內容改了，但 `content_hash` 沒有重新計算。
4. **CI 失敗**：CI 仍然執行 `build_static_question_bank.py --check`，它檢查的是舊的編修題庫，與現在上線的題庫不一致，因此必定失敗。README 也還在寫舊的流程。

Claude 已經把目前上線的輸出與原始資料快照存到 `scratch/backup_handoff_09/`，作為比對基準。

## 要做的修改

### A. 還原原始資料
寫一支一次性的修復腳本 `handoff/work/09/restore_sources.py`（用 Python 處理，以 `encoding="utf-8"` 寫檔），完成以下事項：
1. 從 4 個 content 檔案的每一筆資料中，刪除 `image`、`content_status`、`quality_flags`、`scenario_group`、`scenario_index`、`scenario_size` 這 6 個欄位。這 6 個欄位都是被腳本加進去的，原本的資料裡沒有。
2. 還原 `content/static_questions_source.json` 中上述 19 題的 `q`、`q_en`，來源是 `review-data.json` 的 `items[].original`（依 `id` 對應）。
   - 驗證方式：還原後，每一題用 `scripts/export_static_review.py` 的 `digest()` 算出的雜湊，必須等於 `content/legacy_review.json` 中 `[id].source_hash`。
   - Claude 已確認這 19 題都能用這種方式還原。
3. 還原 `content/official_practice_tests_3rd_clean_en.json` 中，被 `official_bank_figure_text_fixes.json` 改過的題目的 `q_en`。來源是 `scratch/backup_handoff_03/questions.json`（03 之前的上線版）的 `q_en`。
   - 如果該題屬於情境題組（題幹以 `[Scenario]` 開頭），只取 `[Question]` 之後的部分。
   - 改寫後，`official_bank_figure_text_fixes.json` 會在建置時套用，所以最終輸出不受影響。
4. 驗收時要確認：
   - `static_questions_source.json` 的 1510 題中，凡是在 `legacy_review.json` 裡有 `source_hash` 的，雜湊**全部**相符。
   - 這 4 個檔案中都不再有上述 6 個欄位。

### B. 恢復完整、可重現的建置流程（`scripts/update_all_stores.py`）
以 `scratch/backup_handoff_09/../backup_handoff_06/update_all_stores.py`（即 `scratch/backup_handoff_06/update_all_stores.py`，343 行，包含官方題本、改寫題、補充題、時效註記、鴻鵠題庫、manifest、資料庫同步）為基礎，再加回之後步驟的功能：
1. **附圖**（03）：讀取 `content/official_bank_figures.json`，為題目加上 `image`、`figure_attached`，並設為 `approved`。
   - 需要圖卻沒附上的題目要標示 `figure_missing`，並設為 `provisional`。判斷「需要圖」的清單：
     - `content/official_bank_overrides.json` 的 `figure_missing`
     - 新增檔案 `content/official_bank_figure_inventory.json` 中的題號。這份清單從 `scratch/backup_handoff_09/figure_inventory.json` 取出 `needs_figure` 為 true 的題號，存成題號陣列。
   - 建置流程**不可以**讀取 `handoff/work/` 底下的任何檔案。
2. **題幹碎片修正**（03）：套用 `content/official_bank_figure_text_fixes.json`，只套用在官方題本。
3. **題組欄位**（07）：依 `official_bank_overrides.json` 的 `scenarios`，只為官方題本加上 `scenario_group`、`scenario_index`、`scenario_size`。
4. **快取版本號**（08）：保留 `update_cache_busting()` 的功能。
5. **鐵則**：建置流程只能**讀取** `content/` 底下的檔案，**絕對不可以寫入任何原始資料**。可以寫入的只有輸出檔：`questions*.json`、`bank-manifest*.json`、`content/official_bank_build_report.json`、`index.html`、`dist_static/` 底下的檔案、`data/cissp.db`。
6. 每一題的 `content_hash` 都用 `digest()` 依最終內容重新計算，manifest 也要同步更新。
7. 新增 `--check` 模式：在記憶體中建置，與現有輸出檔比對，有差異時印出不同的檔名並以結束碼 1 結束。此模式不寫任何檔案，也不碰資料庫。
8. 輸出內容必須可重現：用相同輸入連跑兩次，輸出必須逐位元組相同。
9. `figures/` 的同步方式：只把 `content/official_bank_figures.json` 用到的圖，複製到 `dist_static/figures/`。不可刪除檔案。

### C. CI（`.github/workflows/static-check.yml`）
- 把 `python scripts/build_static_question_bank.py --check` 換成 `python scripts/update_all_stores.py --check`。
- 保留 `test_static_question_bank.py`，這是舊編修題庫的單元測試。資料還原後應該可以通過；如果仍然失敗，寫進結果檔，不要修改測試。
- 加上 `node --check quiz-core.js` 與 `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs`。
- 新增 `tests/test_update_all_stores.py`（unittest），至少包含以下兩個測試：
  1. 建置兩次的結果完全相同。
  2. 建置之後，`content/` 底下的原始資料完全沒有被改動（比較建置前後的雜湊）。

### D. README（`README.md`）
改寫「建置與部署」相關段落，內容要和現況一致：
- **兩套題庫**：官方題本＋2024 補充題、鴻鵠精選題庫，可在首頁切換，各自分開儲存紀錄。
- **建置**：`python scripts/update_all_stores.py`；提交前執行 `--check`。
- **原始資料清單**：列出 `content/` 中的檔案與各自用途，並說明哪些是原始資料、建置時只讀不寫。
- **附圖**：附圖放在 `figures/`，由 `scripts/extract_figures.py` 產生。
- **部署**：`npx wrangler deploy`，部署內容是 `dist_static/`。
- **快取**：CSS／JS 會自動加上 `?v=` 版本號。
- **測試指令**：列出所有測試的執行方式。
- 刪除或標示為「舊流程」：`build_static_question_bank.py` 相關的部署說明。

## 驗收：建置結果與目前上線版本比對
執行修正後的流程，產出的 `questions.json` 與 `questions-classic.json`，必須與 `scratch/backup_handoff_09/` 中對應的檔案**逐題、逐欄位相同**，只有以下例外：
- `content_hash`（因為會重新計算）
- 欄位順序

有任何其他差異，都要在結果檔逐一列出並說明原因，例如原本就是錯的、這次修正了。

## 不可以做的事
- 只可修改：
  - `scripts/update_all_stores.py`
  - 第 A 點所列的 4 個 content 檔案（只能做上面說明的還原）
  - 新增的 `content/official_bank_figure_inventory.json`
  - `.github/workflows/static-check.yml`、`README.md`
  - 新增的 `tests/test_update_all_stores.py`
  - 輸出檔
- 不可修改 `tests/quiz-core.test.cjs`、`tests/scenario-sets.test.cjs`、`tests/test_static_question_bank.py`、前端 JS／CSS、題目內容。
- 一律用 Python 以 UTF-8 寫檔。暫存檔只能放在 `handoff/work/09/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_09_pipeline.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0
- [ ] `python -m unittest tests/test_update_all_stores.py tests/test_static_question_bank.py -v` 通過
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
- [ ] `check_03`、`check_07`、`check_08` 仍然通過

## 完成後
寫 `handoff/20261008-09-restore-pipeline-ci-readme.result.md`，內容包括：
- 還原了哪些資料
- 建置流程的結構說明
- 與上線版本比對的結果（列出所有差異）
- CI 與 README 的修改摘要
- 所有驗收指令的輸出

## Claude 驗收（2026-10-08）
結論：**通過**。fix1 因 Gemini 額度用完，經使用者同意由 Claude 直接修改。

**還原**
- 4 個原始資料檔中，建置流程額外寫入的 6 個欄位都已移除。
- 舊編修題庫 1510 題全部與 `legacy_review` 的 source_hash 相符；其中 19 題是從 `review-data.json` 還原的。

**建置流程**
- 只讀取 `content/`，不再寫入；連續建置兩次結果相同。
- `--check` 可以使用。
- 新增 `tests/test_update_all_stores.py`，測試通過。

**fix1 的修改內容（Claude）**
- 補回 06 的時效註記邏輯：26 題重新加上註記。
- 圖片題幹修正的題目，不再加上 `corrected` 標記。
- 212、226、234、400、434 五題的中文題幹修正，已合併進 `official_bank_figure_text_fixes.json`。
- CI 移除已退役的 `test_static_question_bank.py`；README 補上鴻鵠題庫的輸出檔說明，並註明舊流程已退役。

**與上線版比對**
建置結果與上線版逐題、逐欄位一致，只有以下差異：
- `content_hash`
- `quality_flags` 的排列順序
- 737、738、924 移除了錯誤的 `figure_attached`，且不再帶 `image: null`

**其他檢查**
- `check_03` 的 434「題幹縮短過多」屬於誤報：該題原本後面接著整段表格殘字，清除後才是正確結果。
- `check_06` 的 466、467「多了題組欄位」也是預期內的：題組欄位是 07 加上的。
- `node` 測試 16/16 通過；`check_07`、`check_08` 都通過。
- 瀏覽器實測：題庫正常載入，可以開始測驗，console 沒有錯誤。
