# 09-fix1｜補回時效註記，並讓建置結果與上線版一致

## 背景（Claude 驗收 09 的結果）
**已完成的部分**：
- 原始資料已經還原。
- `--check` 可以正常運作。
- 題組測試全部通過。

**不一致的部分**：重建出來的 `questions.json` 和上線版本 `scratch/backup_handoff_09/questions.json` 相比，有以下差異：
1. **26 題少了時效註記**（6、9、71、175…）：解析末尾少了「2024 補充：」／「2024 update:」，`quality_flags` 也少了 `currency_note_2024`。原因是基礎版本 `scratch/backup_handoff_06/update_all_stores.py` 是在 06 **之前**備份的，裡面還沒有 06 的註記邏輯。
2. **21 題多了 `corrected` 標記**（108、202、247…）：上線版本沒有這個標記。
3. **212、226、234、400、434 的中文 `q` 又帶回圖上碎片**：例如「讀取請求 Sally 資料檔案」。上線版本的中文題幹是乾淨的。
4. **`test_static_question_bank.py` 的 `test_reproducible_without_database` 失敗**：這個測試檢查的是舊的編修題庫建置流程，要求它的輸出等於根目錄的 `questions.json`。現在上線的已經是官方題庫，這個前提本身就不成立。

**可以接受、不需要處理的差異**：
- 737、738、924 不再帶 `figure_attached`：這三題沒有圖，新版的結果才是正確的。
- 15 題 `quality_flags` 的順序不同。

## 要做的修改
1. **在 `scripts/update_all_stores.py` 補上 06 的時效註記邏輯**：
   - 讀取 `content/currency_audit.json`。
   - 對 `note_zh` 不是空字串的項目，在 `exp`、`detailed_exp` 末尾加上兩個換行和 `note_zh`，在 `exp_en` 末尾加上兩個換行和 `note_en`，並在 `quality_flags` 加上 `currency_note_2024`。
   - 官方題與補充題都要套用，鴻鵠題庫不要套用。
   - 可以參考 `handoff/20261008-06-apply-currency-notes.md`。
2. **不要加 `corrected` 標記**：套用 figure text fixes 的題目，`quality_flags` 不可以出現 `corrected`。
3. **補上 5 題的中文題幹修正**：把 212、226、234、400、434 加進 `content/official_bank_figure_text_fixes.json`，`q` 的值直接用上線版本（`scratch/backup_handoff_09/questions.json`）中該題的 `q`。如果上線版本的 `q` 以【情境】開頭，就只取【題目】之後的文字，避免情境前綴重複出現。寫入時以合併方式更新，不可以整檔覆寫。
4. **CI**：從 `.github/workflows/static-check.yml` 移除 `test_static_question_bank.py`，不要修改這個測試檔。在 README 裡註明：`build_static_question_bank.py` 和這個測試屬於「已退役的舊編修題庫流程」，僅保留作為參考。
5. **README**：補上 `questions-classic.json`（鴻鵠題庫輸出）的說明。
6. 執行 `python scripts/update_all_stores.py` 重建。

## 不可以做的事
同 09；另外不可修改任何測試檔，也不可修改原始題庫資料檔（第 3 點的 fixes 檔除外）。

## 驗收條件
- [ ] `python handoff/check_09_pipeline.py` 顯示 `ALL CHECKS PASSED`；除了上面列為「可以接受」的差異，與上線版本必須完全一致
- [ ] `python -m unittest tests/test_update_all_stores.py -v` 通過
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
- [ ] `check_03`、`check_07`、`check_08` 都顯示 `ALL CHECKS PASSED`
