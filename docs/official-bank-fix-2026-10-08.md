# 官方題本（OPT 第 3 版）題庫修正（2026-10-08）

## 發現的問題
- 64 題答案鍵錯誤：複選題（例：Q15 應為 A,C,D）與配對題在舊版建置中一律被存成 A；Q801、1051、1176 的解析錯位到相鄰章節。
- 44 組情境題組（142 題）的情境文字被接在前一題選項 D 後面，題組本身看不到情境。
- Practice Test 1–4 的 500 題以 `(題號-1)%8+1` 指派領域，且 domain 字串為「Practice Test N」，模擬考權重抽題抽不到、戰績記錯領域。
- 約 80 題有 PDF 轉檔殘字（WP A2、organiza - tion、S AML…）；12 題選項被併進題幹、選項欄空白。
- 原書勘誤：Q1128（答案應為 Hot site）、Q1253（應為 PCI-DSS）、Q1161（smime.p7s 是簽章）、Q1252（MITRE 攻擊生命週期，不是 ATT&CK）。

## 修正方式
- `scripts/reextract_official_practice_tests.py`：改用 pdftotext 文字層重新擷取，產生 `content/official_practice_tests_3rd_clean_en.json`。
- `content/official_bank_overrides.json`：500 題的實際領域、44 組情境（中英）、63 題缺圖標記、勘誤與翻譯修正。
- `scripts/update_all_stores.py`：改讀上述檔案；複選／配對／非四選項共 62 題不發布（清單見 `content/official_bank_build_report.json`），資料庫中設為 is_disabled。
- 前端：情境題分行顯示；Practice Test 篩選改用 `practice_test` 欄位；題目標籤顯示「官方題本／原書附圖題」。

## 結果
發布 1,238 題（標準 1,175、缺圖 63）。領域：D1 176、D2 135、D3 165、D4 160、D5 166、D6 137、D7 168、D8 131。
備份：`scratch/backup_20261008/`（修改前的 questions.json、manifest、前端檔與 cissp.db）。

## 注意
- CI 的 `build_static_question_bank.py --check` 仍以舊來源為準，與目前官方題本版 questions.json 不一致（此不一致在本次修改前就已存在），需決定保留哪條建置流程。
- 下一步：把 47 題複選題改寫為單選、補原書附圖、補 2024 考綱新考點題。
