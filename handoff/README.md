# handoff：交給 Antigravity（Gemini）的工作

依序執行，一次一份。每份跑完後回到 Claude 對話說「01 跑完了」，Claude 會驗收。

| 編號 | 規格 | 驗收腳本 |
|---|---|---|
| 01 | 20261008-01-rewrite-excluded.md（62 題複選／配對題改寫成單選） | check_01_rewrites.py |
| 02 | 20261008-02-new-2024-topics.md（50 題 2024 新考點情境題） | check_02_new_topics.py |
| 03 | 20261008-03-figures.md（補原書附圖） | check_03_figures.py |

## 自動執行
1. 第一次：在 PowerShell 執行 `agy` 完成登入後，輸入 `/exit` 離開。
2. 設定權限（只要一次）：`powershell -ExecutionPolicy Bypass -File handoff\setup-agy-permissions.ps1`
3. 執行：`powershell -ExecutionPolicy Bypass -File handoff\run-handoff.ps1`
   - 只跑某一步：加 `-Steps 01`
   - 紀錄在 `handoff\logs\`，總結在 `handoff\logs\summary.md`
