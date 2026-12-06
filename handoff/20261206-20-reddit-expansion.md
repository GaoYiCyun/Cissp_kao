# 20 Reddit 討論啟發題庫擴充：新增 100 題原創練習題（50 → 150 題）

## 目標
上網搜尋 CISSP 考生在 Reddit r/cissp 討論區常卡關、常爭論、常答錯的觀念，依據這些觀念**自己寫** 100 題原創的四選一情境題。新題加進網站現有的 `reddit-2026` 題庫（「Reddit 討論啟發」），讓這個題庫從 50 題變成 150 題。
每題都要有中英對照的題幹、選項、每個選項的對錯說明和解析，並附上可查證的正式來源作為答案依據。

## 背景
- 題庫原始檔：`content/reddit_2026/`
  - `sources.json`：來源登錄。`sources` 是答案依據（NIST、OWASP 等），`discussions` 是啟發題目的 Reddit 貼文。
  - `batch_01.json`～`batch_05.json`：現有 50 題，每批 10 題。
  - `batch_reviews.json`：每批的編輯複審紀錄。
- 建置與驗證：`scripts/build_reddit_bank.py`，它呼叫 `scripts/build_original_bank.py` 的 `build()`。**動手前先完整讀這兩個檔案**，所有規則都寫在裡面，例如 ID 連號、選項不可重複、解析不可以寫「選項 B」、discussion URL 必須是 `https://www.reddit.com/r/cissp/comments/...`、`content_sha256` 必須等於 `batch_fingerprint(items, registry)`。
- 先讀 `batch_03.json`～`batch_05.json` 和 `batch_reviews.json`，照現有題目的格式、深度和風格來寫。
- 中文用語：`handoff/10-zh-tw-glossary.md`，以及 `handoff/20261206-19-dual-review.md` 的「已裁定術語」段落（衝突時以後者為準），必須照用。

## 版權與誠信（最重要，違反就整批作廢）
- **不可以複製或改寫任何現成題目**，包括 Reddit 貼文或留言裡貼出的題目、商業題庫（Sybex／Official Practice Tests、Boson、Pocket Prep、LearnZapp、Destination Certification、Thor、Wentz、Cybrary 等）、題庫網站，以及任何「考試回憶題」（違反 ISC2 保密協議）。
- Reddit 討論只用來找**教學方向**，也就是哪些觀念容易混淆、考生在哪裡推理錯。情境、選項和說明都必須由你自己寫。
- 不可以在題目或說明中引用貼文原文。
- 不可以捏造 URL、貼文標題或日期。每個 discussion 和 source 都要真的打開過，資料要跟頁面一致。
- 答案的依據只能是 `sources` 裡的正式來源，不可以用 Reddit 當答案依據。

## 要做的事

### 1. 網路研究
- 搜尋並實際閱讀 r/cissp 的貼文，優先找 2025～2026 年的。適合的貼文類型：
  - 觀念混淆，例如「X vs Y 差在哪」。
  - 題目解析爭論，例如「為什麼答案是 C 不是 B」。這類貼文只取爭論的觀念，不取題目本身。
  - 考後心得裡提到的弱點或出題方向。
  - 「管理者思維」的判斷題討論。
- 新增**至少 25 個**不同的 discussion 到 `sources.json` 的 `discussions`。
  - key 用簡短英文。
  - `url` 用標準格式 `https://www.reddit.com/r/cissp/comments/<id>/<slug>/`，不可以帶查詢參數。
  - `title` 照貼文標題。
  - `published_at` 是貼文日期（YYYY-MM-DD）。
  - `checked_at` 填 `2026-12-06`。
  - `kind` 用 `concept_ambiguity`、`learning_method`、`exam_experience` 或 `question_debate`。
  - `note` 用繁體中文，說明這篇啟發了什麼教學方向，並註明不是答案依據。格式參考現有條目。
- 每個 discussion 最多啟發 6 題新題。
- **不可以修改**現有的 discussions 和 sources 條目，只能新增。前 20 題的內容雜湊有回歸測試。

### 2. 答案依據來源
- 每題至少 1 個 `references`，`section` 要具體到章節或控制項編號，例如 `AC-6(5)`、`Section 3.2`。
- 優先使用公開的一手來源：NIST SP／FIPS／CSWP、ISC2 官方頁面（考綱、道德守則）、OWASP、IETF RFC、CISA、CIS Controls、EUR-Lex（GDPR）等。
- 新來源加進 `sources`，格式為 `{"title": ..., "url": "https://..."}`，網址必須是 https，而且要真的開得了。

### 3. 撰寫 100 題（batch_06.json～batch_15.json）
- ID 從 2026151 連號到 2026250，每批 10 題。
- 各 domain 的新增題數必須剛好是：D1 16、D2 10、D3 13、D4 13、D5 13、D6 12、D7 13、D8 10。
  - `task_id` 要符合 2024 考綱，而且不能超過 `TASK_LIMITS`。
- 每題的欄位跟現有題目相同：`id`、`domain_id`、`task_id`、`topic`、`item_type`、`inspiration`、`q`、`q_en`、`options`（4 個，各有 `zh`、`en`、`why`）、`ans`、`exp`、`exp_en`、`references`。
- **品質要求**：
  - 要有單一最佳答案。其他選項要是「看起來合理但有明確缺陷」的干擾項，讀完說明的人要能理解為什麼它們比較差。
  - 以情境判斷為主，符合 CISSP 的管理者／風險思維。純定義背誦題不超過 10 題。
  - 新題的 `topic` 彼此不可以重複，也不可以和現有 50 題的 topic 或觀念重疊（見 `questions-reddit-2026.json`）。題幹不可以和 `questions.json`、`questions-classic.json`、`questions-original-2026.json` 的任何題目相同。
  - `item_type` 至少用 12 種，任何一種不可以超過 18 題。可以沿用現有的類型名稱，例如 `risk_tradeoff`、`process_sequence`、`failure_diagnosis`、`test_design`、`evidence_evaluation`、`role_assignment`、`architecture_review`、`assurance_limits`、`calculation`、`constraint_analysis`、`control_selection`、`model_application`、`rule_interpretation`、`metric_interpretation`、`change_readiness`、`code_review`，也可以新增。
  - 正確答案位置要平均：100 題中 A、B、C、D 各 22～28 題。
  - 正確選項不可以總是最長的那一個：正確選項的中文明顯最長的題目，不超過 15 題。
  - 不可以出現「以上皆是／皆非」，解析和 `why` 也不可以寫選項字母（題目會洗牌）。
  - 中英文意思必須一致，中文要通順、使用台灣用語。`why` 和 `exp` 用中文寫，`exp_en` 用英文寫。
  - 題目內容必須正確、不過時，例如 NIST SP 800-63-4、800-61 Rev.3、CSF 2.0、800-88 Rev.2 都已經是新版。不確定的事實就不要出成題目。

### 4. 自我複審（每批都要做，而且要跟撰寫分開）
寫完一批後，換成審查者的角度重讀：
- 先不看 `ans`，自己作答，確認只有一個最佳答案，而且就是 `ans`。
- 逐一檢查每個干擾項是否可能也對。如果可能也對，就改題。
- 檢查中英一致和術語。
- 確認來源章節真的支持答案。

接著在 `batch_reviews.json` 新增該批紀錄，格式照現有：
- `reviewed_at` 填 `2026-12-06`，`reviewer_type` 填 `separate_ai_editorial`，`status` 填 `editorial_pass`，`unresolved` 填 `[]`。
- `checks` 用現有的 6 項。
- `notes` 用中文具體寫出這批改了什麼。
- `content_sha256` 用 `original.batch_fingerprint(items, registry)` 計算。
- 在 `registry_extension_note` 後面追加一段，說明 2026-12-06 新增第六至第十五批和新來源。

`sources.json` 有變動，所以第 1～5 批的 `content_sha256` 也要重新計算。**只更新這個欄位**，那幾批的題目和其他欄位都不可以改。`sources.json` 的 `checked_at` 改成 `2026-12-06`，`allocation` 改成下面的新值。

### 5. 程式與頁面
- `scripts/build_reddit_bank.py`：`ALLOCATION` 改成 `{"1": 24, "2": 15, "3": 20, "4": 20, "5": 19, "6": 18, "7": 19, "8": 15}`（總計 150，符合最大餘數法）。其他規則不變。
- `sources.json` 的 `allocation_method` 文字改成 150 題（1 題約 0.67 個百分點）。
- `quiz-core.js` 的 `bankConfig`：`count` 改成依題庫決定，`original-2026` 維持 50，`reddit-2026` 改成 150。
- `index.html` 的選項文字改成 `Reddit 討論啟發 150 題・2026-12 擴充`；`review.html` 改成 `Reddit 討論啟發 150 題・每批 10 題審查`。
- 測試只能更新數量相關的斷言，不可以刪除或放寬其他檢查：
  - `tests/reddit-bank.test.cjs`：50 改成 150。
  - `tests/test_reddit_bank.py`：
    - 題數 150、批次數 15。
    - `item_type_counts` 總和 150。
    - `legacy_unclassified` 仍是 20。
    - additions 的單一類型上限改成 26（130 題的 20%）。
    - 最大餘數法測試裡的 50 改成 150。
    - 前 20 題雜湊測試不可以改，而且必須通過。
- 建置：執行 `python scripts/update_all_stores.py`，它會重建所有輸出並同步 `dist_static/`。
  - 另一個工作階段可能同時在修改 `content/translation_fixes.json`。如果建置因為跟本任務無關的原因失敗，就改成執行 `python scripts/build_reddit_bank.py`，並在結果檔中寫明失敗訊息。

## 允許修改的檔案
- `content/reddit_2026/` 底下：`sources.json`、`batch_reviews.json`，以及新增的 `batch_06.json`～`batch_15.json`
- `scripts/build_reddit_bank.py`、`quiz-core.js`、`index.html`、`review.html`
- `tests/reddit-bank.test.cjs`、`tests/test_reddit_bank.py`
- 建置產物：`questions-reddit-2026.json`、`bank-manifest-reddit-2026.json`、`review-data-reddit-2026.json`，以及 `update_all_stores.py` 產生或同步的檔案，包括 `dist_static/`
- 結果檔 `handoff/20261206-20-reddit-expansion.result.md`

## 不可以做的事
- 不可以修改 `batch_01.json`～`batch_05.json` 的內容，也不可以修改現有的 discussions 和 sources 條目。
- 不可以修改 `content/translation_fixes.json`、`questions.json` 的來源檔或其他題庫。
- 不可以刪除檔案；不可以 git commit、push、reset、checkout。

## 驗收條件（完成後自己先跑，把實際輸出寫進結果檔）
- [ ] `python scripts/build_reddit_bank.py` 成功，顯示 150 題，domain 分布等於新的 `ALLOCATION`。
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0。
- [ ] `python -m unittest tests.test_reddit_bank tests.test_original_bank tests.test_update_all_stores tests.test_precision_review` 全部通過。
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 全部通過。
- [ ] 結果檔要列出：
  - 新增的 discussions，包括標題、URL、啟發了哪些題號。
  - 新增的 sources。
  - 100 題各自的 domain、topic、item_type、ans 一覽表。
  - 答案位置分布、item_type 分布、正確選項最長的題數。
  - 自我複審時改掉的題目和原因。

## Claude 驗收（2026-12-06）：結構通過，內容需 fix1
- 33 個新 discussion 用 Reddit oEmbed 比對標題全部相符；41 個新 source 均可開啟（CISA 兩頁回 403 為反爬蟲，網址正確）。
- 既有 sources／discussions、第 1～5 批未變；`--check`、CI 27 個 Python 測試與 36 個 node 測試通過。
- 5 個子代理逐題複核：100 題答案皆正確，但錯誤選項普遍是稻草人、部分正解長度洩題、數處章節號與中英不一致（171 筆）→ 寫成 fix1。
