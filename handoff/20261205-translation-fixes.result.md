# 2026-12-05 題庫翻譯修正結果

已依清單順序套用全部 2,855 筆修正，共影響 1,049 題。建置版本為 `1884a60c582f5b8a`。`--check`、逐題比對、指定抽查、建置失敗測試與 36 個 Node 測試均通過。CI 指定的 27 個 Python 測試中，26 個通過，1 個與本次規格衝突。

## 異動檔案

- `content/translation_fixes.json` 與交接清單逐位元組相同。
- `scripts/update_all_stores.py` 在精確性審核後套用翻譯修正，彙整命中次數異常的項目，並更新受影響題目的品質標記與內容雜湊。
- `questions.json`、`bank-manifest.json`、`review-data.json` 及各自在 `dist_static/` 下的同名檔案。
- `content/official_bank_build_report.json` 記錄新版本與品質標記數量。
- `handoff/20261205-translation-fixes.result.md` 記錄本次驗收結果。

## 驗收指令與實際輸出

完整建置在暫存複本執行，因為腳本也會寫入前端及其他題庫。僅將上述七個建置產物複製回工作區。`--check`、逐題比對與 CI 測試均針對工作區執行。

### `python scripts/update_all_stores.py`

結束碼 `0`。

```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
Saved 1750 questions, excluded 0; manifest 1884a60c582f5b8a
Domains: {'1': 248, '2': 191, '3': 232, '4': 221, '5': 231, '6': 199, '7': 236, '8': 192} Status: {'approved': 1750, 'provisional': 0}
Classic: Saved 1319 questions; manifest 7d069f2e39159953
```

### `python scripts/update_all_stores.py --check`

結束碼 `0`。

```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
All output files match. (Check mode passed)
```

### 逐題比對與指定抽查

以 Python 讀取建置前封存的工作區 `questions.json`，比對全部題目的 ID 與順序，依清單重播各欄位的替換，再核對完整題目、標記、雜湊及靜態發佈複本。結束碼 `0`。

```text
2855 ordered fixes verified against the original list; 1049 changed questions.
1750 questions compared; 0 differences in ans, *_en, domain, domain_id; 0 unexpected question or field changes.
Q952 a = 氣隙（實體隔離）按鈕
Q952 q contains「物理安全」: 0
Q295 q contains「已被竄改」: 0
Root and dist_static copies match for questions.json, review-data.json and bank-manifest.json.
```

### 暫存複本的失敗測試

在暫存清單中，將 Q2 的前兩筆 `current` 分別改為不存在的字串及出現三次的「風險」，再執行 `python scripts/update_all_stores.py`。建置列出兩筆錯誤並以 `1` 結束。測試程式核對診斷內容，還原暫存清單後以 `0` 結束。

```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
Translation fixes failed:
id=2 field=q source=001|2|q|0 hits=0
id=2 field=q source=001|2|q|1 hits=3
Build exit code: 1
Temporary fix list restored byte-for-byte.
```

### `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`

結束碼 `0`。

```text
✔ bank configuration preserves legacy storage and isolates original progress (0.968ms)
✔ bank-tagged backups cannot cross banks (0.2719ms)
✔ all original questions remain bilingual and correctly keyed after shuffling (4.7876ms)
✔ editorial references escape content and reject non-HTTPS URLs (0.3831ms)
✔ review report covers five complete batches and only new questions (0.6091ms)
✔ coverage exhausts a round before repeats and shares progress across filters (1.4078ms)
✔ coverage detects new/changed questions and stale submissions do not double-count (1.5802ms)
✔ partly completed scenarios retain remaining questions and context (0.4473ms)
✔ shuffle preserves answer text, bilingual options and explanation references (0.4171ms)
✔ unresolved and position-dependent choices retain canonical order (0.3443ms)
✔ all published items preserve correct option through permutations (20.1147ms)
✔ legacy Domain 7 labels merge without losing counts (0.4276ms)
✔ new day clears daily counters and broken streak (0.0837ms)
✔ backup schema validates before any caller writes (0.2882ms)
✔ explanation formatting never renders injected HTML (0.2356ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.292ms)
✔ storage transaction rolls back an intermediate failure (0.2711ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.2443ms)
✔ scoreSession scores answered questions only and tracks order and domains (0.3508ms)
✔ simulation time limit scales at 72 seconds per question (0.0576ms)
✔ pass tendency checks sample size before accuracy thresholds (0.117ms)
✔ timing excludes unanswered items, ranks slow responses and keeps fast mistakes in quiz order (0.1982ms)
✔ session records contain only aggregate results and timing (0.1737ms)
✔ weak domains use official weights and rank small samples last (0.1625ms)
✔ history prepends the new record and keeps 50 without mutating input (0.1079ms)
✔ backup supports optional session history and rejects invalid records (0.523ms)
✔ reddit bank config and backups are isolated from all existing banks (0.8453ms)
✔ fifty questions preserve every bilingual choice and explanation through shuffling (4.7279ms)
✔ discussion provenance is labelled separately and safely escaped (2.4353ms)
✔ static pages expose the new bank and all deployment assets are synced (14.0246ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (1.7362ms)
  ✔ 同一題不會重複出現 (0.173ms)
  ✔ 總題數不超過 targetCount + 4 (0.1968ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.1027ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (0.451ms)
✔ expandScenarioSets (4.2804ms)
ℹ tests 36
ℹ suites 0
ℹ pass 36
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 155.8586
```

### `python -m unittest discover -s tests -p test_update_all_stores.py -v`

結束碼 `0`。

```text
test_content_unmodified (test_update_all_stores.TestUpdateAllStores.test_content_unmodified) ... ok
test_reproducibility (test_update_all_stores.TestUpdateAllStores.test_reproducibility) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.798s

OK
```

### `python -m unittest discover -s tests -p test_precision_review.py -v`

結束碼 `1`。

```text
test_stale_source_fails_closed (test_precision_review.PrecisionReviewTests.test_stale_source_fails_closed) ... ok
test_targeted_changes_keep_answer_keys_and_provenance (test_precision_review.PrecisionReviewTests.test_targeted_changes_keep_answer_keys_and_provenance) ... ok
test_untouched_questions_are_not_promoted (test_precision_review.PrecisionReviewTests.test_untouched_questions_are_not_promoted) ... FAIL

======================================================================
FAIL: test_untouched_questions_are_not_promoted (test_precision_review.PrecisionReviewTests.test_untouched_questions_are_not_promoted)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Code\CisspWeb\tests\test_precision_review.py", line 33, in test_untouched_questions_are_not_promoted
    if not new.get('precision_review'): self.assertEqual(old,new)
                                        ~~~~~~~~~~~~~~~~^^^^^^^^^
AssertionError: {'id'[78 chars]餘的風險水平。哪個術語最能描述這一當前的風險水平？', 'q_en': 'Gavin is [1476 chars]e7b'} != {'id'[78 chars]餘的風險水準。哪個術語最能描述這一當前的風險水準？', 'q_en': 'Gavin is [1505 chars]cb6'}
Diff is 2769 characters long. Set self.maxDiff to None to see it.

----------------------------------------------------------------------
Ran 3 tests in 0.392s

FAILED (failures=1)
```

### `python -m unittest discover -s tests -p test_original_bank.py -v`

結束碼 `0`。

```text
test_build_is_reproducible_and_source_is_unchanged (test_original_bank.OriginalBankTests.test_build_is_reproducible_and_source_is_unchanged) ... ok
test_changed_answer_requires_another_review (test_original_bank.OriginalBankTests.test_changed_answer_requires_another_review) ... ok
test_changed_source_requires_another_review (test_original_bank.OriginalBankTests.test_changed_source_requires_another_review) ... ok
test_count_allocation_and_bilingual_options (test_original_bank.OriginalBankTests.test_count_allocation_and_bilingual_options) ... ok
test_english_explanation_changes_content_hash (test_original_bank.OriginalBankTests.test_english_explanation_changes_content_hash) ... ok
test_no_id_or_exact_stem_collision_with_legacy_banks (test_original_bank.OriginalBankTests.test_no_id_or_exact_stem_collision_with_legacy_banks) ... ok
test_output_sync_and_check_mode_detect_dist_drift (test_original_bank.OriginalBankTests.test_output_sync_and_check_mode_detect_dist_drift) ... ok
test_reference_and_choice_validation_even_with_updated_signoff (test_original_bank.OriginalBankTests.test_reference_and_choice_validation_even_with_updated_signoff) ... ok
test_review_ids_must_match_the_reviewed_batch (test_original_bank.OriginalBankTests.test_review_ids_must_match_the_reviewed_batch) ... ok
test_rounding_is_largest_remainder (test_original_bank.OriginalBankTests.test_rounding_is_largest_remainder) ... ok
test_unresolved_review_blocks_release (test_original_bank.OriginalBankTests.test_unresolved_review_blocks_release) ... ok

----------------------------------------------------------------------
Ran 11 tests in 0.328s

OK
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
```

### `python -m unittest discover -s tests -p test_reddit_bank.py -v`

結束碼 `0`。

```text
test_additions_have_varied_reasoning_types (test_reddit_bank.RedditBankTests.test_additions_have_varied_reasoning_types) ... ok
test_all_batch_reviews_are_required (test_reddit_bank.RedditBankTests.test_all_batch_reviews_are_required) ... ok
test_count_quota_bilingual_and_provenance (test_reddit_bank.RedditBankTests.test_count_quota_bilingual_and_provenance) ... ok
test_discussion_changes_invalidate_reviews (test_reddit_bank.RedditBankTests.test_discussion_changes_invalidate_reviews) ... ok
test_existing_twenty_question_payloads_are_unchanged (test_reddit_bank.RedditBankTests.test_existing_twenty_question_payloads_are_unchanged) ... ok
test_future_review_date_is_rejected (test_reddit_bank.RedditBankTests.test_future_review_date_is_rejected) ... ok
test_missing_inspiration_rejected_even_after_rehash (test_reddit_bank.RedditBankTests.test_missing_inspiration_rejected_even_after_rehash) ... ok
test_monoculture_is_rejected_even_with_refreshed_hashes (test_reddit_bank.RedditBankTests.test_monoculture_is_rejected_even_with_refreshed_hashes) ... ok
test_no_exact_duplicates_or_id_collisions_with_existing_banks (test_reddit_bank.RedditBankTests.test_no_exact_duplicates_or_id_collisions_with_existing_banks) ... ok
test_original_fifty_still_matches_frozen_outputs (test_reddit_bank.RedditBankTests.test_original_fifty_still_matches_frozen_outputs) ... ok
test_output_sync_check_is_read_only (test_reddit_bank.RedditBankTests.test_output_sync_check_is_read_only) ... ok

----------------------------------------------------------------------
Ran 11 tests in 0.665s

OK
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
```

## 待確認

`tests/test_precision_review.py` 的 `test_untouched_questions_are_not_promoted`（第 33 行）要求凡無 `precision_review` 的題目，`build(apply_precision=False)` 與 `build()` 的完整題目都要相等。依交接規格，前者保留修訂前基準，後者必須套用翻譯修正。此次有 1,047 題只有翻譯修正而無 `precision_review`，第一個觸發斷言的是 Q2。若要保留這兩種建置語意並讓 CI 全數通過，需另行授權調整該測試，讓它區分精確性審核與翻譯修正。
