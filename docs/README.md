# Cisspweb_git 公開版教學

這份文件是給準備把專案放到 GitHub 的版本使用。重點是：

- 先把私密設定留在本機
- 再把可重現的流程寫進 repo
- 最後只上傳程式碼、教學與範例設定

## 1. 安裝需求

- Python 3.14+
- Windows PowerShell
- SQLite 內建即可

## 2. 本機啟動

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python launcher.py
```

如果你只想本機測試，不需要填外部服務也可以先跑起來。

## 3. 翻譯與題庫匯入

```powershell
python scripts\import_content.py
python scripts\import_pdf_question_bank.py
python scripts\translate_content.py
python scripts\translate_pdf_question_bank.py
python scripts\audit_practice_question_quality.py
```

建議順序是：

1. 先匯入原始內容
2. 再做翻譯
3. 用稽核腳本找錯譯
4. 針對高風險術語人工修正
5. 需要時再重新跑翻譯

## 4. 公開版上傳前檢查

- `.env` 沒有被提交
- `data/` 內的資料庫沒有被提交
- 翻譯快取與稽核報告沒有被提交
- 打包產物沒有被提交
- 自訂網域、內部憑證、tunnel token 沒有被寫進文件

## 5. 建議的翻譯原則

- 以台灣繁體中文為主
- 專有名詞固定用同一套譯法
- 選項字母 `A/B/C/D` 不翻譯
- 縮寫先保留，再補中文
- 避免逐字翻譯造成不自然的中文句型
