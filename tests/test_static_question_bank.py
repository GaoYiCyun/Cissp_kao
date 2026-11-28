import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import build_static_question_bank as builder


class StaticBankTests(unittest.TestCase):
    def test_atomic_write_preserves_previous_file_on_replace_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'bank.json'
            builder.atomic_write(path,'original')
            with patch.object(builder.os,'replace',side_effect=OSError('locked')):
                with self.assertRaises(OSError): builder.atomic_write(path,'replacement')
            self.assertEqual(path.read_text(),'original')
            self.assertEqual(list(Path(directory).iterdir()),[path])

    def test_audit_covers_all_candidates_without_inventing_accuracy(self):
        questions, report = builder.build_bank()
        result = builder.audit(questions,builder.read('static_questions_source.json'),report)
        self.assertEqual(len(result['items']),report['source_questions'])
        self.assertEqual(len({r['id'] for r in result['items']}),len(result['items']))
        self.assertEqual(result['bank_version'],report['version'])
        self.assertEqual(result['issue_counts']['semantic_review_pending'],report['status_counts']['provisional'])

    def test_release_and_provenance(self):
        questions, report = builder.build_bank()
        self.assertEqual(report['published_questions'], len(questions))
        self.assertIsNone(report['accuracy'])
        self.assertEqual(set(report['approved_domains']), set(range(1, 9)))
        self.assertTrue({1138,1502,1531,1573,1686}.isdisjoint(q['id'] for q in questions))
        signatures = [(builder.normalize(q['q_en']), tuple(sorted(builder.normalize(q[k]) for k in 'abcd')),
                       builder.normalize(q[q['ans'].lower()])) for q in questions]
        self.assertEqual(len(signatures), len(set(signatures)))
        for q in questions:
            self.assertEqual(len(q['content_hash']), 64)
            if q['content_status'] == 'approved':
                self.assertEqual(q['reviewer_type'], 'agent_editorial')
                self.assertTrue(q['task_id'].startswith(str(q['domain_id'])+'.'))
                self.assertTrue(q['source_reference'].startswith('https://'))
                self.assertIsNone(q['source_page'], 'Web references must not inherit legacy PDF page numbers')
            else:
                self.assertEqual(q['review_dimensions']['meaning'], 'unverified')

    def test_changed_content_cannot_retain_approval(self):
        original_read = builder.read
        def changed(name):
            data = original_read(name)
            if name == 'editorial_revisions.json': data['9']['a'] += ' tampered'
            return data
        with patch.object(builder, 'read', side_effect=changed):
            questions, report = builder.build_bank()
        self.assertNotIn(9, [q['id'] for q in questions])
        self.assertIn({'id':9,'reason':'editorial_review_stale'}, report['excluded'])

    def test_reproducible_without_database(self):
        expected, _ = builder.build_bank(database='nonexistent.db')
        for name in ['questions.json','dist_static/questions.json']:
            self.assertEqual(expected, json.loads((builder.ROOT/name).read_text(encoding='utf-8')))

    def test_position_dependent_question_is_not_shuffled(self):
        q = dict(q='Which?', q_en='Which?', a='One', b='Two', c='Three', d='All of the above',
                 exp='Answer D', quality_flags=[])
        builder.tokenize_references(q)
        self.assertFalse(q['shuffle_safe'])


if __name__ == '__main__': unittest.main()
