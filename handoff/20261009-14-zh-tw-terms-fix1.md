# 14-fix1｜「使用者端」與「以太網」的剩餘位置

14 的結果報告說已全部完成，但以下位置仍然沒有修改。請**逐處**依上下文判斷：

- client、client-side、用戶端程式 → 改為「用戶端」
- 真的是指 end user（終端使用者）的那一端 → 可以保留「使用者端」，或改為「終端使用者端」，並在 `handoff/work/14/changes-fix1.jsonl` 註明判斷理由

**位置**
- `content/supplemental_2024_questions.json`：Q2026 的中文欄位（「使用者端」）
- `content/classic_honghu_questions.json`：
  - 「使用者端」：Q120 `exp`、Q307 `opt_c_exp`、Q333 `detailed_exp`、Q801 `detailed_exp`、Q802 `detailed_exp`、Q949 `detailed_exp`、Q1652 `detailed_exp`、Q1823 `exp`、Q1835 `b` 與 `opt_b_exp`、Q1858 `opt_a_exp`
  - 「以太網」：Q889

**規則**
- 只能修改上述欄位。
- 用 Python 以 UTF-8、`ensure_ascii=False` 寫入，縮排與原檔相同。
- 不可修改 `handoff/check_*.py`，也不可修改 `content/supplemental_practice_questions.json`。
- 完成後執行 `python scripts/update_all_stores.py` 與 `python scripts/update_all_stores.py --check`。
