# CISSP Practice Hub

一個以 Flask + SQLite 建置的 CISSP 練習與複習平台。

這份 README 是公開版說明，已刻意避開本機密鑰、資料庫內容、封閉部署資訊與任何私人網域設定。

## 特色

- CISSP glossary / 術語庫查詢與學習
- PDF 題庫練習
- 即時答題模式與批次作答模式
- 學習分析頁，追蹤正確率與弱項
- 題目回報與管理員審核流程
- AI 翻譯與翻譯品質稽核腳本
- 翻譯候選版本、匿名語意盲測與人工審核
- 中文優先／中英對照／英文優先顯示模式

## 快速開始

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python launcher.py
```

預設會開啟：

```text
http://127.0.0.1:5000
```

## Cloudflare 靜態版

Cloudflare Pages / Workers Assets 使用 `dist_static/`，不需要 Flask、SQLite 或伺服器環境變數。發布前先依本機審核資料庫重建題庫：

```powershell
python scripts\build_static_question_bank.py
npx wrangler deploy
```

建置器會保留 `content/static_questions_source.json` 作為原始來源，將 QA 通過與待人工複核題目寫入 `questions.json` 和 `dist_static/questions.json`，並排除審核阻擋、拼寫異常及完全重複題。摘要報告輸出至 `data/static_question_bank_report.json`；`data/` 報告與資料庫不應提交至公開 Git。

前端預設使用「嚴格模式」，只抽 QA 通過題目；「完整練習」會加入待人工複核題目並顯示警示標籤。QA 通過代表自動規則與發布條件通過，不等同官方背書或人工保證正確。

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

## 文件

- [公開版教學](./docs/README.md)
- [翻譯規範](./docs/translation-guidelines.md)
- [安全說明](./SECURITY.md)
