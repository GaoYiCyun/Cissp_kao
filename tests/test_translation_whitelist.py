from __future__ import annotations

import unittest

from app.translation import validate_question_translation, validate_question_translation_warnings


class TranslationWhitelistTests(unittest.TestCase):
    def test_sql_terms_are_not_flagged_as_ascii_fragments(self) -> None:
        source_fields = {
            "prompt_zh": "Which of the following is used to create and delete views and relations within tables?",
            "option_a_zh": "SQL Data Definition Language",
            "option_b_zh": "SQL Data Manipulation Language",
            "option_c_zh": "SQL Data Relational Language",
            "option_d_zh": "SQL Data Identification Language",
            "explanation_zh": "DML is used for SELECT, INSERT, UPDATE, DELETE.",
        }
        translated_fields = {
            "prompt_zh": "下列哪一項用於在資料表中建立與刪除視圖與關聯？",
            "option_a_zh": "SQL 資料定義語言（SQL Data Definition Language，DDL）",
            "option_b_zh": "SQL 資料操作語言（SQL Data Manipulation Language，DML）",
            "option_c_zh": "SQL 資料關聯語言（SQL Data Relational Language）",
            "option_d_zh": "SQL 資料識別語言（SQL Data Identification Language）",
            "explanation_zh": "DML（資料操作語言）主要用於查詢與修改資料列，例如 SELECT、INSERT、UPDATE、DELETE。",
        }
        self.assertEqual(validate_question_translation(source_fields, translated_fields), {})

    def test_laws_and_standards_are_allowed_in_chinese_context(self) -> None:
        source_fields = {
            "prompt_zh": "Which law governs health data privacy and what standard applies to payment card processing?",
            "option_a_zh": "HIPAA and PCI DSS",
            "option_b_zh": "GDPR and NIST SP 800-53",
            "option_c_zh": "",
            "option_d_zh": "",
            "explanation_zh": "HIPAA, PCI DSS, and GDPR are all common compliance terms.",
        }
        translated_fields = {
            "prompt_zh": "下列哪一項法規與標準分別對應健康資料隱私與支付卡處理？",
            "option_a_zh": "HIPAA 與 PCI DSS",
            "option_b_zh": "GDPR 與 NIST SP 800-53",
            "option_c_zh": "",
            "option_d_zh": "",
            "explanation_zh": "HIPAA、PCI DSS 與 GDPR 都是常見的合規名詞。",
        }
        failures = validate_question_translation(source_fields, translated_fields)
        self.assertNotIn("option_a_zh", failures)
        self.assertNotIn("option_b_zh", failures)
        self.assertNotIn("explanation_zh", failures)

    def test_brand_and_product_names_are_allowed(self) -> None:
        source_fields = {
            "prompt_zh": "Which platform provides directory services and which database product is from Microsoft?",
            "option_a_zh": "Active Directory and Microsoft SQL Server",
            "option_b_zh": "Linux and Oracle",
            "option_c_zh": "",
            "option_d_zh": "",
            "explanation_zh": "Active Directory and Microsoft SQL Server are product names.",
        }
        translated_fields = {
            "prompt_zh": "哪一個平台提供目錄服務，且哪一個資料庫產品來自 Microsoft？",
            "option_a_zh": "Active Directory 與 Microsoft SQL Server",
            "option_b_zh": "Linux 與 Oracle",
            "option_c_zh": "",
            "option_d_zh": "",
            "explanation_zh": "Active Directory 與 Microsoft SQL Server 都是產品名稱。",
        }
        failures = validate_question_translation(source_fields, translated_fields)
        self.assertNotIn("option_a_zh", failures)
        self.assertNotIn("option_b_zh", failures)
        self.assertNotIn("explanation_zh", failures)

    def test_paths_and_named_fire_suppressant_can_remain_literal(self) -> None:
        source_fields = {
            "option_a_zh": "/etc/shadow",
            "option_b_zh": "windows/system32",
            "option_c_zh": "Halon",
        }
        translated_fields = dict(source_fields)

        self.assertEqual(validate_question_translation(source_fields, translated_fields), {})

    def test_english_ratio_is_review_warning_not_hard_failure(self) -> None:
        source_fields = {
            "explanation_zh": "Acme Experimental Enterprise Quantum Security Exchange Architecture Control Framework Platform Protocol."
        }
        translated_fields = {
            "explanation_zh": "Acme Experimental Enterprise Quantum Security Exchange Architecture Control Framework Platform Protocol 是一種架構。"
        }

        self.assertEqual(validate_question_translation(source_fields, translated_fields), {})
        warnings = validate_question_translation_warnings(translated_fields)
        self.assertIn("explanation_zh", warnings)


if __name__ == "__main__":
    unittest.main()
