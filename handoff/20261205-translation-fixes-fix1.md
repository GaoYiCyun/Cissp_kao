# 翻譯修正 fix1：baseline 建置也要套用翻譯修正

## 目標
讓 `tests/test_precision_review.py` 的 `test_untouched_questions_are_not_promoted` 重新通過，並維持上一輪的翻譯修正結果。

## 背景與證據
- 上一輪（`handoff/20261205-translation-fixes.md`）只在 `build(apply_precision=True)` 時套用 `apply_translation_fixes`。
- `build(apply_precision=False)` 是「精確性修訂前」的 baseline，這個測試要求沒有 `precision_review` 的題目跟 baseline 完全相同。現在約 1000 題的中文只在完整建置裡被修正，所以測試失敗；CI（`.github/workflows/static-check.yml`）也會失敗。
- 另外，`review-data.json` 是拿完整建置跟 baseline 比對產生的，翻譯修正不屬於精確性修訂，不應該出現在那份比對裡。

## 要做的修改（只改 `scripts/update_all_stores.py`）
1. `build()` 在兩種模式下都要套用翻譯修正：
   - `apply_precision=True`：維持現在的位置（`apply_reviews` 之後），維持**嚴格**模式，也就是任一筆命中次數不是 1 就讓建置失敗。
   - `apply_precision=False`：在同樣的位置（`return` 之前）套用，但用**寬鬆**模式，命中次數不是 1 的那筆就略過，不報錯。原因是有精確性修訂的題目在 baseline 裡的文字不同。
   - 做法建議：`apply_translation_fixes(questions, strict=apply_precision)`。
2. 其他行為不變（`detailed_exp`、`content_hash`、`translation_reviewed_2026` 標記）。
3. 重新執行 `python scripts/update_all_stores.py`。跟上一輪一樣，如果腳本會寫到規格外的檔案，就在暫存複本建置，只把允許的產物複製回來。

允許修改的檔案：`scripts/update_all_stores.py`、建置產物（`questions.json`、`bank-manifest.json`、`review-data.json`、`content/*report.json`，以及 `dist_static/` 下的同名檔），以及結果檔 `handoff/20261205-translation-fixes-fix1.result.md`。

## 不可以做的事
- 不可以修改 `content/translation_fixes.json` 或任何測試。
- 不可以修改前端檔案；不可以刪除檔案；不可以 git commit、push、reset、checkout。

## 驗收條件
- [ ] `questions.json` 跟上一輪的結果完全相同（翻譯修正仍然全部生效；只有 `review-data.json` 會有變化）。
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0。
- [ ] `.github/workflows/static-check.yml` 裡列出的所有 Python 測試和 `node --test` 全部通過，把實際輸出寫進結果檔。

## Claude 驗收（2026-12-05）：通過
- `questions.json` 跟第一輪結果逐位元組相同；`--check` 通過。
- CI 的 4 個 Python 測試檔、node --test 36/36 都通過。
- 完整 `unittest discover` 有 7 個失敗，但在乾淨的 HEAD 上也是同樣 7 個，是既有問題，不在 CI 範圍內。
