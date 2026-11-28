# 07-fix1｜題組成員共用附圖＋排除題組後補足題數

## 背景（Claude 驗收 07 時發現）
1. **題組成員缺圖**：03 只把圖掛在題組的第一題，同組其他題被放進了 `official_bank_figures_skipped.json`，所以仍然是 `figure_missing`／`provisional`。受影響的題組：
   - S174：174–176，共用 `figures/174.png`
   - S313：313–315
   - S329：329–331
   - S417：417–419
   - S518：518–520
   - S584：584–585 等

   依 `handoff/20261008-03-figures.items.json`，同一個 `id` 底下 `scenario_question_ids` 列出的所有題號，都應該共用同一張圖。
2. **排除題組後題數不足**：`startQuiz` 呼叫 `expandScenarioSets` 時，如果有題組被整組排除，或剔除重複後題數變少，現在不會補題，畫面還會顯示「此條件目前只有 N 題」。實際上題庫裡還有足夠的題目。

## 要做的修改
1. **補上題組成員的圖**
   - 對 `handoff/20261008-03-figures.items.json` 中每一個已經有圖的 `id`，把它 `scenario_question_ids` 裡所有題號都加進 `content/official_bank_figures.json`，指向同一張圖。
   - 同時把這些題號從 `content/official_bank_figures_skipped.json` 移除。
   - 寫入時以合併方式更新，不可以整檔覆寫。
2. **修改 `quiz-core.js` 的 `expandScenarioSets`**
   - 展開與修剪之後，若題數少於 `targetCount`，從 `pool` 中尚未選到的題目補足：先補非題組題；仍然不夠時，可以補整個題組，但不能超過 `targetCount + 4`。
   - 題組仍然要整組出現、依序排列、不可重複；被排除的題組不可補回來。
   - 只有 `pool` 真的不夠時，題數才會少於 `targetCount`。
3. **新增測試**：在 `tests/scenario-sets.test.cjs` 新增一個測試，涵蓋「有題組被排除時，會從 pool 補足到 targetCount」。
4. **重建**：執行 `python scripts/update_all_stores.py`，並同步 `dist_static/`。

## 不可以做的事
- 不可修改 `tests/quiz-core.test.cjs`、其他圖檔、題目內容。
- 不可破壞以下既有功能：題庫切換、分開儲存、手機浮動列、附圖顯示、題組標籤與情境折疊。
- 暫存檔只能放在 `handoff/work/07/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_07_scenario_sets.py` 與 `python handoff/check_03_figures.py` 都顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 全部通過
- [ ] 所有題組中，不再有成員的 `content_status` 不是 `approved`（缺圖的題組除外）

## 完成後
更新 `handoff/20261008-07-scenario-sets.result.md`，加上 fix1 段落。
