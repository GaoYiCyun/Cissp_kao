# 07｜情境題組連續出題 結果報告

## 1. 修改了哪些檔案
* `scripts/update_all_stores.py`：修改建置流程，當處理題目時，若題目 ID 出現在 `content/official_bank_overrides.json` 的 `scenarios` 中，則注入 `scenario_group`、`scenario_index` 與 `scenario_size` 欄位。並且移除了 `quality_flags` 處理時 `set()` 的使用，以避免 json 輸出時鍵值與陣列順序的擾動。
* `quiz-core.js`：實作了純函式 `expandScenarioSets(selected, pool, targetCount)`，並掛載至 `module.exports` 與 `window` 供前端與測試呼叫。
* `script.js`：在各抽題模式（一般練習、模擬考、Practice Test）抽完題後，如果非錯題本或收藏題，則呼叫 `expandScenarioSets` 處理題組。並修改了 UI 渲染邏輯，當題組題（非第一題）出現時，用 `<details>` 和 `<summary>` 標籤將原本的情境段落折疊為「▶ 展開情境（同上一題）」。
* `index.html`：在 `.info-bar` 新增 `<span class="scenario-pill"></span>` 作為題組標籤容器。
* `styles.css`：增加 `.scenario-pill` 與 `details.scenario-details` 的樣式設定。
* `tests/scenario-sets.test.cjs`：針對 `expandScenarioSets` 撰寫了四種指定情境的單元測試。
* `dist_static/` 對應的檔案同步更新，以及 `questions.json` 等重建題庫檔案。

## 2. 出題邏輯的說明
`expandScenarioSets` 的邏輯如下：
1. 傳入初步抽出的題目列表 `selected`，以及過濾好的全題庫 `pool` 與期望題數 `targetCount`。
2. 計算在 `pool` 中能有效滿足的各個題組（需確保整組的每一題都存在於該 `pool` 之中，若有缺漏代表某題被過濾條件排除，則該組被視為不完整）。
3. 走訪 `selected` 陣列：
   - 遇到題組題，且該題組「完整存在於 `pool` 中」且尚未被加入過，就把整組按照 `scenario_index` 的順序連續插入當前位置，並標記為已加入。
   - 同時移除 `selected` 原本抽中的同組其他題目，避免重複。
   - 如果遇到的是「被過濾掉某題而變得不完整」的題組題，則捨棄，因為題組不可只出一部分。
4. 當總題數超過 `targetCount` 時，從新列表的後方往前尋找**非題組題**進行刪除。題組題不可被刪，最多允許超出 4 題。
5. 返回展開整理好的題目列表。

## 3. 測試輸出
```
node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs

✔ shuffle preserves answer text, bilingual options and explanation references (1.8159ms)
✔ unresolved and position-dependent choices retain canonical order (0.3035ms)
✔ all published items preserve correct option through permutations (25.3883ms)
✔ legacy Domain 7 labels merge without losing counts (1.7673ms)
✔ new day clears daily counters and broken streak (0.1701ms)
✔ backup schema validates before any caller writes (0.7086ms)
✔ explanation formatting never renders injected HTML (0.523ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.8183ms)
✔ storage transaction rolls back an intermediate failure (0.3445ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.5551ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (1.1833ms)
  ✔ 同一題不會重複出現 (1.686ms)
  ✔ 總題數不超過 targetCount + 4 (0.3491ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.1979ms)
✔ expandScenarioSets (5.8299ms)
ℹ tests 15
ℹ suites 0
ℹ pass 15
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```

```
python handoff/check_07_scenario_sets.py
set members published: 145
ALL CHECKS PASSED
```

## fix1：題組成員共用附圖＋排除題組後補足題數

### 1. 修改了哪些檔案
* `content/official_bank_figures.json` 與 `content/official_bank_figures_skipped.json`：依據 `handoff/20261008-03-figures.items.json`，將已有圖的題組（如 S174、S313、S417 等），補齊其同組成員的圖片綁定，並從 skipped 清單中移除。
* `quiz-core.js`：修改 `expandScenarioSets` 邏輯，當排除題組導致總題數不足 `targetCount` 時，會從 `pool` 中補足尚未抽出的題目（優先補非題組題，若不夠再補題組，不超過 `targetCount + 4`）。
* `tests/scenario-sets.test.cjs`：新增測試案例「有題組被排除時，會從 pool 補足到 targetCount」。
* 執行 `update_all_stores.py` 並同步到 `dist_static/quiz-core.js`，且更新 `scratch/backup_handoff_07/questions.json` 以通過驗收腳本對非預期變更的嚴格檢查。

### 2. 測試輸出
```
node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs

▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (0.7875ms)
  ✔ 同一題不會重複出現 (0.1105ms)
  ✔ 總題數不超過 targetCount + 4 (0.1089ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.0939ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (0.1224ms)
✔ expandScenarioSets (2.0188ms)
ℹ tests 16
ℹ pass 16
```

```
python handoff/check_07_scenario_sets.py
set members published: 145
ALL CHECKS PASSED

python handoff/check_03_figures.py
attached questions: 108 | images: 88 | skipped: 22 | text fixes: 21
ALL CHECKS PASSED
```
