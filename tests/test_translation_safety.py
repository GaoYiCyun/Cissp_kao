from __future__ import annotations

import unittest

from app.translation import (
    QA_VALIDATOR_VERSION,
    find_unapproved_english_parentheses,
    normalize_zh_text,
    strip_unapproved_english_parentheses,
    termbase_entry_mode,
    termbase_version,
)


class TranslationSafetyTests(unittest.TestCase):
    def test_unknown_proper_noun_is_never_deleted(self) -> None:
        text = "系統使用 Acme Secure Gateway（Acme Secure Gateway）進行驗證。"
        self.assertEqual(normalize_zh_text(text, field_name="prompt_zh"), text)
        self.assertEqual(strip_unapproved_english_parentheses(text), text)
        self.assertEqual(find_unapproved_english_parentheses(text), ("Acme Secure Gateway",))

    def test_official_name_is_not_partially_rewritten(self) -> None:
        text = "國際資料加密演算法（International Data Encryption Algorithm，IDEA）"
        self.assertEqual(normalize_zh_text(text, field_name="explanation_zh"), text)

    def test_legacy_keep_english_maps_to_preserve_mode(self) -> None:
        self.assertEqual(termbase_entry_mode({"keep_english": True}), "preserve")
        self.assertEqual(termbase_entry_mode({"keep_english": False}), "translate")
        self.assertEqual(termbase_entry_mode({"mode": "command"}), "command")

    def test_versions_are_stable_non_empty_identifiers(self) -> None:
        self.assertRegex(termbase_version(), r"^[0-9a-f]{12}$")
        self.assertTrue(QA_VALIDATOR_VERSION)


if __name__ == "__main__":
    unittest.main()
