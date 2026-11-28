# 05｜手機版浮動答題列修正＋首頁可切換題庫來源 (完成報告)

## 改了哪些檔案
- `index.html`：新增 `id="setupBank"` 題庫選擇下拉選單；移除回饋畫面 `.exp-header` 內重複的圖示。
- `script.js`：實作 localStorage 題庫切換（`cissp_bank_source`），依據題庫動態切換存取鍵名；動態載入對應的 `.json` 檔案；首頁與測驗中的過濾器、品質標籤依題庫自動變更。
- `styles.css`：更新 `@media (max-width: 768px)` 裡的 `.quiz-floating-dock` 樣式（包含 `env(safe-area-inset-bottom)`、移除不需要的樣式與動畫）；加入 `#view-quiz-room.active { padding-bottom: 96px; }` 防止內容被浮動列遮擋；修正 `.pill-options` 為自動換行。
- `dist_static/index.html`, `dist_static/script.js`, `dist_static/styles.css`：與根目錄同步複製。

## localStorage 鍵名對照表
| 儲存項目 | Official 題庫 (官方題本＋2024補充題) | Classic 題庫 (鴻鵠精選題庫) |
| --- | --- | --- |
| 題庫來源設定 | `cissp_bank_source` | `cissp_bank_source` |
| 錯題本 | `official_cissp_mistakes` | `cissp_mistakes` |
| 錯題紀錄 | `official_cissp_mistake_records` | `cissp_mistake_records` |
| 收藏題 | `official_cissp_bookmarks` | `cissp_bookmarks` |
| 戰績與統計 | `official_cissp_stats` | `cissp_stats` |
| 題庫版本清單 | `official_cissp_bank_version` | `cissp_bank_version` |

## 驗收指令的輸出
**1. python handoff/check_05_ui.py**
```text
ALL CHECKS PASSED
```

**2. node --check script.js**
(執行成功無任何語法錯誤輸出)

**3. node --test tests/quiz-core.test.cjs**
```text
✔ shuffle preserves answer text, bilingual options and explanation references (0.7357ms)
✔ unresolved and position-dependent choices retain canonical order (0.1118ms)
✔ all published items preserve correct option through permutations (11.6366ms)
✔ legacy Domain 7 labels merge without losing counts (1.2323ms)
✔ new day clears daily counters and broken streak (0.3617ms)
✔ backup schema validates before any caller writes (0.6938ms)
✔ explanation formatting never renders injected HTML (0.1958ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.2505ms)
✔ storage transaction rolls back an intermediate failure (0.2683ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.3464ms)
ℹ tests 10
ℹ suites 0
ℹ pass 10
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 100.66
```

## 待確認事項
1. **手機版 UI 高度確認**：Claude 需於瀏覽器透過 375×812 實測底部答題列是否成功縮限在 ≤ 72px，並確認 Safe Area Inset 是否有正確生效、頁面是否不再發生水平捲動。
2. **重整機制**：目前切換題庫來源時使用 `location.reload()` 達成初始化，此為確保所有陣列變數（`allQuestions` 等）與狀態被乾淨重置的最佳做法，請確認此體驗是否符合預期。
