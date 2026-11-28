from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts import build_original_bank as original


class OriginalBankTests(unittest.TestCase):
    def test_count_allocation_and_bilingual_options(self):
        questions, manifest, report = original.build()
        self.assertEqual(len(questions), 50)
        self.assertEqual(Counter(str(q['domain_id']) for q in questions), original.ALLOCATION)
        self.assertEqual(len({q['id'] for q in questions}), 50)
        self.assertEqual(manifest['domain_weights'], original.WEIGHTS)
        self.assertEqual(report['bank_version'], manifest['version'])
        self.assertEqual(len(report['batches']), 5)
        for question in questions:
            self.assertEqual(question['source_bank'], 'original-2026')
            self.assertFalse(question['editorial_review']['independent_validation'])
            self.assertTrue(question['exp_en'])
            for letter in 'abcd':
                self.assertTrue(question[letter])
                self.assertTrue(question[letter + '_en'])
                self.assertTrue(question['opt_' + letter + '_exp'])

    def test_rounding_is_largest_remainder(self):
        floors = {d: 50 * w // 100 for d, w in original.WEIGHTS.items()}
        remaining = 50 - sum(floors.values())
        rank = sorted(floors, key=lambda d: (-(50 * original.WEIGHTS[d] % 100), int(d)))
        for domain in rank[:remaining]:
            floors[domain] += 1
        self.assertEqual(floors, original.ALLOCATION)
        self.assertLessEqual(max(abs(original.ALLOCATION[d] * 2 - w) for d, w in original.WEIGHTS.items()), 1)

    def test_build_is_reproducible_and_source_is_unchanged(self):
        before = {p.name: p.read_bytes() for p in original.SOURCE.glob('*.json')}
        self.assertEqual(original.build(), original.build())
        self.assertEqual(before, {p.name: p.read_bytes() for p in original.SOURCE.glob('*.json')})

    def mutate_source(self, mutation):
        directory = tempfile.TemporaryDirectory(prefix='.original-bank-test-', dir=original.ROOT)
        self.addCleanup(directory.cleanup)
        source = Path(directory.name) / 'source'
        shutil.copytree(original.SOURCE, source)
        mutation(source)
        return source

    def test_changed_answer_requires_another_review(self):
        def mutate(source):
            path = source / 'batch_01.json'
            items = original.load(path)
            items[0]['ans'] = 'C'
            path.write_text(json.dumps(items), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'stale editorial review'):
            original.build(self.mutate_source(mutate))

    def test_changed_source_requires_another_review(self):
        def mutate(source):
            path = source / 'sources.json'
            registry = original.load(path)
            registry['sources']['authn']['title'] = 'Unreviewed edition'
            path.write_text(json.dumps(registry), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'stale editorial review'):
            original.build(self.mutate_source(mutate))

    def test_unresolved_review_blocks_release(self):
        def mutate(source):
            path = source / 'batch_reviews.json'
            data = original.load(path)
            data['batches'][0]['unresolved'] = ['ambiguous answer']
            path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'unresolved review'):
            original.build(self.mutate_source(mutate))

    def test_review_ids_must_match_the_reviewed_batch(self):
        def mutate(source):
            path = source / 'batch_reviews.json'
            data = original.load(path)
            data['batches'][0]['question_ids'][0] = 2026050
            path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'review question IDs mismatch'):
            original.build(self.mutate_source(mutate))

    def test_reference_and_choice_validation_even_with_updated_signoff(self):
        def mutate(source):
            path = source / 'batch_01.json'
            items = original.load(path)
            items[0]['options'][0]['why'] = ''
            path.write_text(json.dumps(items), encoding='utf-8')
            reviews_path = source / 'batch_reviews.json'
            reviews = original.load(reviews_path)
            reviews['batches'][0]['content_sha256'] = original.batch_fingerprint(items, original.load(source / 'sources.json'))
            reviews_path.write_text(json.dumps(reviews), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'incomplete option'):
            original.build(self.mutate_source(mutate))

    def test_english_explanation_changes_content_hash(self):
        question = original.build()[0][0]
        raw = deepcopy(question)
        expected = raw.pop('content_hash')
        self.assertEqual(original.fingerprint(raw), expected)
        raw['exp_en'] += ' changed'
        self.assertNotEqual(original.fingerprint(raw), expected)

    def test_output_sync_and_check_mode_detect_dist_drift(self):
        with tempfile.TemporaryDirectory(prefix='.original-bank-test-', dir=original.ROOT) as directory:
            root = Path(directory)
            original.write_outputs(root=root)
            original.write_outputs(root=root, check=True)
            path = root / 'dist_static' / original.OUTPUT_FILES[0]
            path.write_text('[]', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Stale or missing'):
                original.write_outputs(root=root, check=True)
            self.assertEqual(path.read_text(), '[]')

    def test_no_id_or_exact_stem_collision_with_legacy_banks(self):
        questions = original.build()[0]
        for filename in ['questions.json', 'questions-classic.json']:
            legacy = original.load(original.ROOT / filename)
            self.assertFalse({q['id'] for q in questions} & {q['id'] for q in legacy})
            for field in ['q', 'q_en']:
                self.assertFalse({q[field].strip().casefold() for q in questions} &
                                 {q.get(field, '').strip().casefold() for q in legacy})


if __name__ == '__main__':
    unittest.main()
