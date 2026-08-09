from __future__ import annotations

import unittest

from app.reference_materials import ReferenceSearcher, search_reference_index


class ReferenceMaterialsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = {
            "chunks": [
                {
                    "chunk_id": "question-pdf:page:1",
                    "source_id": "question-pdf",
                    "source_name": "questions.pdf",
                    "source_path": "questions.pdf",
                    "locator": "page 1",
                    "authority": "source_artifact",
                    "supports_repairs": False,
                    "text": "A damaged question says Classless Internet Domain Routing.",
                },
                {
                    "chunk_id": "guide:page:10",
                    "source_id": "guide",
                    "source_name": "guide.pdf",
                    "source_path": "guide.pdf",
                    "locator": "page 10",
                    "authority": "published_study_guide",
                    "supports_repairs": True,
                    "text": "CIDR means Classless Inter-Domain Routing.",
                },
            ]
        }

    def test_repair_search_excludes_question_source_artifact(self) -> None:
        hits = search_reference_index(self.index, "CIDR Classless routing")

        self.assertEqual([item["source_id"] for item in hits], ["guide"])

    def test_searcher_can_include_supplementary_sources_for_discovery(self) -> None:
        searcher = ReferenceSearcher(self.index, repair_sources_only=False)

        hits = searcher.search("Classless Internet Domain Routing", limit=2)

        self.assertEqual(len(hits), 2)
        self.assertIn("question-pdf", {item["source_id"] for item in hits})


if __name__ == "__main__":
    unittest.main()
