# CISSP Practice Hub

目前發布目標為 Cloudflare 純靜態 CISSP 練習平台，部署目錄為 `dist_static/`。

## 建置與部署

這個平台目前發布為 Cloudflare 純靜態網站，不依賴後端。

- **兩套題庫**：官方題本＋2024 補充題、鴻鵠精選題庫，可在首頁切換，各自分開儲存紀錄。
- **建置**：`python scripts/update_all_stores.py`；提交前請執行 `python scripts/update_all_stores.py --check` 確保資料一致。
- **附圖**：附圖放在 `figures/`，由 `scripts/extract_figures.py` 產生。
- **部署**：`npx wrangler deploy`，部署內容是 `dist_static/`。
- **快取**：CSS／JS 會在建置時自動加上 `?v=` 版本號。

### 原始資料清單

建置流程只會**讀取** `content/` 中的檔案，不會寫入任何原始資料。輸出內容包含 `questions.json`／`bank-manifest.json`（官方題本＋補充題）、`questions-classic.json`／`bank-manifest-classic.json`（鴻鵠題庫），以及同步到 `dist_static/` 的副本。
- `official_practice_tests_3rd_clean_en.json`：官方題本英文版
- `official_practice_tests_3rd_translated.json`：官方題本翻譯
- `official_bank_overrides.json`：領域分類、情境題組、勘誤
- `official_bank_figures.json`：附圖設定
- `official_bank_figure_inventory.json`：需要附圖的題號清單
- `official_bank_figure_text_fixes.json`：題幹修復
- `supplemental_2024_questions.json`：2024 補充題
- `currency_audit.json`：時效註記
- `classic_honghu_questions.json`：鴻鵠精選題庫

### 測試指令

專案包含 Python 與 Node.js 的單元測試與靜態檢查，執行方式如下：

```powershell
python scripts/update_all_stores.py --check
python -m unittest tests/test_update_all_stores.py -v
node --check script.js
node --check review.js
node --check quiz-core.js
node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs
```

> 已退役的舊流程：`scripts/build_static_question_bank.py` 與 `tests/test_static_question_bank.py` 屬於舊的編修題庫建置流程，已不再用於發布，也不在 CI 中執行，僅保留作為參考。

## 環境設定

請先從 [`.env.example`](./.env.example) 複製出本機 `.env`，再填入需要的值。

常見欄位：

- `SECRET_KEY`: Flask session key
- `OPENAI_API_KEY`: 只在你要跑翻譯 / enrichment 腳本時需要
- `USD_TWD_RATE`: API 成本換算台幣的估算匯率；建議定期依牌告匯率更新
- `ADMIN_PASSWORD_HASH`: 管理員登入用，建議使用 hash，不要直接放明碼
- `ALLOWED_HOSTS`: 部署時允許的 Host

## 資料匯入與翻譯

這個專案的內容主要由腳本匯入到 SQLite，翻譯也會寫回資料庫。

常見流程：

```powershell
python scripts\import_content.py
python scripts\import_pdf_question_bank.py
python scripts\translate_content.py
python scripts\translate_pdf_question_bank.py
python scripts\audit_practice_question_quality.py
```

如果你要提高翻譯正確性，建議先修高優先度問題，再重新跑翻譯或 enrichment。

執行不覆寫正式題庫的 20 題語意 benchmark：

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_translation_semantics.py --sample-size 20 --model gpt-5.6-terra
```

報告可由管理員登入後，在「翻譯測試區」查看並保存人工判定。頁面上的 QA 規則通過率只代表格式與自動規則，不代表翻譯正確率。

### 前端分批翻譯

管理員登入後可從導覽列進入「AI 翻譯工作台」：

1. 選擇只補缺漏或全庫重翻，以及 Luna 或 Terra。
2. 瀏覽器逐題呼叫 API，每 10 題交由 `gpt-5.6-sol` 獨立審核。
3. 可修復的翻譯問題會交回翻譯模型定向修復，再由 Sol 複審。
4. 只有 Agent 評分 5/5、來源有效、沒有語意問題且 QA 通過的題目會寫回；其餘自動退回並保留快照紀錄。
5. 頁面會把初翻、初審、修復、複審的 token 與費用分開，並顯示美元、台幣、目前實際費用及全部完成預估。

初翻預估會在至少完成一題後出現；完整的 Agent 審核預估會在第一批 10 題審完後出現。各階段都依任務實際 input、cached input、output tokens 計算，不使用固定 token 猜測值。費率採 Standard 短上下文，核對來源為 [OpenAI API Pricing](https://developers.openai.com/api/docs/pricing)。台幣僅為規劃估算，實際請款仍以發卡行匯率與手續費為準。

## 翻譯原則

- 使用台灣慣用的繁體中文
- 專有名詞要一致，不要同一個詞每頁翻不同
- `A / B / C / D` 選項標籤不要翻譯
- `TCSEC`、`TCB`、`NCSC`、`PP`、`ST`、`ALE` 這類縮寫通常保留英文，旁邊補中文解釋
- `policy`、`access control`、`authentication`、`authorization` 這類 CISSP 核心詞要固定用法

## 公開版安全原則

以下內容不要提交到 GitHub：

- `.env`
- `data/*.db`
- `data/*.json`、`data/*.jsonl`、`data/*.csv`
- `instant_quiz_state/`
- `build/`、`dist/`
- `*.exe`、`*.spec`
- Cloudflare tunnel token 或其他部署金鑰

## 專案結構

- `app/`: Flask 應用、路由、模板、靜態檔
- `scripts/`: 匯入、翻譯、稽核與 enrichment 腳本
- `deploy/`: Caddy、Cloudflare Tunnel、Waitress 相關部署腳本
- `data/`: 本機資料庫與翻譯快取
- `docs/`: 教學與維護文件

## 原創情境題 50 題

前端「題庫來源」可選擇「原創情境題 50 題」，或開啟 `index.html?bank=original-2026`。
新題庫採獨立 JSON 與學習紀錄，不覆寫既有官方題本或鴻鵠題庫，也不把舊版統計混入原創題。

本批依 [ISC2 2024 年考綱](https://www.isc2.org/certifications/cissp/cissp-certification-exam-outline)權重，
將 50 題分配為 D1 至 D8：`8 / 5 / 7 / 7 / 6 / 6 / 6 / 5`。
採最大餘數法，同餘數按領域編號排序；13% 無法用 50 題精確表示，因此各配置 6 或 7 題。
此配額適用完整 50 題，不表示較小的隨機練習樣本必定維持相同比例。
2027-04-15 新考綱生效後需重新檢視，不能把這批題目標成新版考綱認證。

- 來源與權重：`content/original_2026/sources.json`。
- 雙語題目、四選項與逐項中文解析：`content/original_2026/batch_01.json` 至 `batch_05.json`。
- 每十題編輯複審紀錄：`content/original_2026/batch_reviews.json`，前端 `review.html?bank=original-2026` 可查看。
- 題目、答案或來源修改後，內容指紋會失效；需重新檢查並更新實際審查紀錄，不能只改指紋略過複審。
- AI 編寫與編輯複審不代表獨立盲測、人工專家驗證或某個正確率；來源網址支持觀念，不代表來源機構認可題目。
- 新增原創題不會替既有商業教材內容取得公開散布授權；公開部署仍須另外確認舊題庫授權。

```powershell
python scripts/build_original_bank.py
python scripts/build_original_bank.py --check
python -m unittest discover -s tests -p test_original_bank.py -v
node --test tests/original-bank.test.cjs
```

此建置只輸出原創題資料至根目錄與 `dist_static`。日常完整靜態建置使用
`python scripts/update_all_stores.py`，會一併同步網頁資產與新題庫；不會自動呼叫付費翻譯 API。
沒有執行 Cloudflare 部署或 Git 推送時，線上網站不會因此自動更新。

## Reddit 討論啟發的原創補充題

前端選擇「Reddit 討論啟發 50 題・2026-11 擴充」，或開啟 `index.html?bank=reddit-2026`。
題號 `2026101` 至 `2026150`，與另一套原創 50 題及舊題庫的資料、收藏、錯題、統計和備份隔離。
2026-11-04 在原有 20 題後新增 30 題，保留原 20 題 ID、內容雜湊及實際複審日期。
完整 50 題依同一考綱權重採最大餘數法分配，D1 至 D8 為 `8 / 5 / 7 / 7 / 6 / 6 / 6 / 5`；
同餘數以領域編號排序。每題代表 2 個百分點，因此不能精確重現考綱百分比，小樣本練習也不保證同配額。

- 查找日期為 2026-10-24 及 2026-11-04；另加入 10-27 關於過度明顯答案提示的學習討論。日期是討論日期，不是題目實際出現在考試的日期。
- Reddit 只提供閱讀情境、釐清措辭與比較干擾選項的教學方向，並不是這 50 題的原題或答案來源。
- 不搬運商業題庫轉貼，不使用回憶真題、考試外流題或留言中的考場細節。
- 每題解析分開顯示正式答案依據與「Reddit 討論啟發」，並保留貼文日期及用途說明。
- 原始雙語資料、來源及每十題複審紀錄位於 `content/reddit_2026/`；審查頁為 `review.html?bank=reddit-2026`。
- 題目、答案或來源變更會使複審指紋失效，必須實際重新審查，不可只更新指紋。
- AI 編輯複審不是獨立盲測或人工專家認證；不以 Reddit 按讚數、考生分數或程式測試通過率推算題庫正確率。
- 新增題標記思考類型；建置要求至少十種，單一類型不超過新增題的 20%，並拒絕重複主題標籤。這是編輯規則，不是官方題型比例或語意去重證明。
- 審查頁的「考點覆蓋與風險分布」會列出思考類型；介面仍是四選一，不是 CAT 或官方進階題型模擬。
- 參考來源採用 NIST 800-88 Rev.2、800-61 Rev.3、800-63 第四版及 CSWP 39upd1 等適用版本；較舊的模型、連線及持續營運原理仍明確標示來源，不因年代較早就視為錯誤。
- 本次查找範圍、排除項目及擴增界線記錄在 `content/reddit_2026/expansion_audit.json`。近期討論多為學習心得；尚無學員難度／鑑別度數據，不能把更多生成題數當成更接近真實考試的證據，也未設定未來自動排程。

```powershell
python scripts/build_reddit_bank.py
python scripts/build_reddit_bank.py --check
python -m unittest discover -s tests -p test_reddit_bank.py -v
node --test tests/reddit-bank.test.cjs
```

完整靜態建置 `python scripts/update_all_stores.py` 也會同步此題庫、審查頁與網頁資產至 `dist_static`。
僅重建此題庫資料時不會修改原本 50 題；本次新增不包含 Cloudflare 部署、Git 推送或付費 API 呼叫。

## 文件

- [公開版教學](./docs/README.md)
- [翻譯規範](./docs/translation-guidelines.md)
- [安全說明](./SECURITY.md)
