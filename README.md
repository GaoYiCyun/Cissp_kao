# Cisspweb_git

Public GitHub version of CISSP Practice Hub.

一個以 Flask + SQLite 建置的 CISSP 練習與複習平台。

這份 README 是公開版說明，已刻意避開本機密鑰、資料庫內容、封閉部署資訊與任何私人網域設定。

## 特色

- CISSP glossary / 術語庫查詢與學習
- PDF 題庫練習
- 即時答題模式與批次作答模式
- 學習分析頁，追蹤正確率與弱項
- 題目回報與管理員審核流程
- AI 翻譯與翻譯品質稽核腳本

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

## 環境設定

請先從 [`.env.example`](./.env.example) 複製出本機 `.env`，再填入需要的值。

常見欄位：

- `SECRET_KEY`: Flask session key
- `OPENAI_API_KEY`: 只在你要跑翻譯 / enrichment 腳本時需要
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
