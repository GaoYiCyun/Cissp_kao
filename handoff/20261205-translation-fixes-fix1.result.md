# 2026-12-05 翻譯修正 fix1 驗收結果

`test_untouched_questions_are_not_promoted` 已通過。逐題比對完整建置與 baseline，1,745 題完全相同，差異集中在有精確性修訂的 5 題（Q523、Q993、Q1117、Q1150、Q1224）。完整題庫保有 1,049 題的 `translation_reviewed_2026` 標記，版本為 `1884a60c582f5b8a`。

## 變更與產物比對

`scripts/update_all_stores.py` 在兩種建置的最後一步套用同一份有序翻譯清單。完整建置要求每筆恰好命中一次，baseline 遇到零次或多次命中時略過該筆並繼續。

完整建置在暫存複本執行。重建前後，根目錄與 `dist_static/` 的 `questions.json` 均與上一輪逐位元組相同，SHA-256 為 `36010fc4f29c84561466288913799032baa4f0f23d783270b14ba759604df086`。兩份 `bank-manifest.json` 與 `content/official_bank_build_report.json` 的雜湊也與建置前相同。

本次只回寫根目錄與 `dist_static/` 的 `review-data.json`。已核對兩份檔案內容相同，SHA-256 為 `73d72f2066a5bfecf32e28906fe83fb624b49e615c52ba98b7d0fbef8369aa96`。

## 驗收指令與實際輸出

工作區使用 Windows、Python 3.14.3 與 Node.js 24.14.0 執行 `.github/workflows/static-check.yml` 所列指令。`--check`、27 個 Python 測試、36 個 Node 測試及 3 項 JavaScript 語法檢查皆通過。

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

### `python -m unittest discover -s tests -p test_update_all_stores.py -v`

結束碼 `0`。

```text
test_content_unmodified (test_update_all_stores.TestUpdateAllStores.test_content_unmodified) ... ok
test_reproducibility (test_update_all_stores.TestUpdateAllStores.test_reproducibility) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.483s

OK
```

### `python -m unittest discover -s tests -p test_precision_review.py -v`

結束碼 `0`。

```text
test_stale_source_fails_closed (test_precision_review.PrecisionReviewTests.test_stale_source_fails_closed) ... ok
test_targeted_changes_keep_answer_keys_and_provenance (test_precision_review.PrecisionReviewTests.test_targeted_changes_keep_answer_keys_and_provenance) ... ok
test_untouched_questions_are_not_promoted (test_precision_review.PrecisionReviewTests.test_untouched_questions_are_not_promoted) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.402s

OK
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
test_unresolved_review_blocks_release (test_original_bank.OriginalBankTests.test_unresolved_review_blocks_release) ... original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
ok

----------------------------------------------------------------------
Ran 11 tests in 0.224s

OK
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
test_output_sync_check_is_read_only (test_reddit_bank.RedditBankTests.test_output_sync_check_is_read_only) ... original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
ok

----------------------------------------------------------------------
Ran 11 tests in 0.402s

OK
```

### `node --check script.js`

結束碼 `0`。指令無輸出。

### `node --check review.js`

結束碼 `0`。指令無輸出。

### `node --check quiz-core.js`

結束碼 `0`。指令無輸出。

### `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`

結束碼 `0`。

```text
✔ bank configuration preserves legacy storage and isolates original progress (1.4421ms)
✔ bank-tagged backups cannot cross banks (0.3082ms)
✔ all original questions remain bilingual and correctly keyed after shuffling (5.2416ms)
✔ editorial references escape content and reject non-HTTPS URLs (0.6252ms)
✔ review report covers five complete batches and only new questions (0.6834ms)
✔ coverage exhausts a round before repeats and shares progress across filters (0.7779ms)
✔ coverage detects new/changed questions and stale submissions do not double-count (0.7638ms)
✔ partly completed scenarios retain remaining questions and context (0.2817ms)
✔ shuffle preserves answer text, bilingual options and explanation references (0.3012ms)
✔ unresolved and position-dependent choices retain canonical order (0.128ms)
✔ all published items preserve correct option through permutations (22.3733ms)
✔ legacy Domain 7 labels merge without losing counts (0.412ms)
✔ new day clears daily counters and broken streak (0.0892ms)
✔ backup schema validates before any caller writes (0.3014ms)
✔ explanation formatting never renders injected HTML (0.2548ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.273ms)
✔ storage transaction rolls back an intermediate failure (0.1931ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.3238ms)
✔ scoreSession scores answered questions only and tracks order and domains (0.4904ms)
✔ simulation time limit scales at 72 seconds per question (0.0602ms)
✔ pass tendency checks sample size before accuracy thresholds (0.1256ms)
✔ timing excludes unanswered items, ranks slow responses and keeps fast mistakes in quiz order (0.1973ms)
✔ session records contain only aggregate results and timing (0.1645ms)
✔ weak domains use official weights and rank small samples last (0.1694ms)
✔ history prepends the new record and keeps 50 without mutating input (0.1234ms)
✔ backup supports optional session history and rejects invalid records (0.4186ms)
✔ reddit bank config and backups are isolated from all existing banks (0.7883ms)
✔ fifty questions preserve every bilingual choice and explanation through shuffling (4.7214ms)
✔ discussion provenance is labelled separately and safely escaped (5.4622ms)
✔ static pages expose the new bank and all deployment assets are synced (58.7567ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (0.5273ms)
  ✔ 同一題不會重複出現 (0.1059ms)
  ✔ 總題數不超過 targetCount + 4 (0.109ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.097ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (0.1091ms)
✔ expandScenarioSets (2.3177ms)
ℹ tests 36
ℹ suites 0
ℹ pass 36
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 183.2188
```
