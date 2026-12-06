from collections import Counter
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts import build_original_bank as original
from scripts import build_reddit_bank as reddit


class RedditBankTests(unittest.TestCase):
    def test_existing_twenty_question_payloads_are_unchanged(self):
        # Pin the entire previous release, including content hashes used by progress migration.
        self.assertEqual(original.fingerprint(reddit.build()[0][:20]),
                         '5fc82c126de3d4bf085489868be53b8b53672fc8aef105984987a16a2162d1b8')

    def test_additions_have_varied_reasoning_types(self):
        questions, _, report = reddit.build()
        additions = questions[20:]
        types = Counter(q['item_type'] for q in additions)
        self.assertGreaterEqual(len(types), 10)
        self.assertLessEqual(max(types.values()), 26)
        self.assertEqual(sum(report['item_type_counts'].values()), 150)
        self.assertEqual(report['item_type_counts']['legacy_unclassified'], 20)

    def test_monoculture_is_rejected_even_with_refreshed_hashes(self):
        source = self.source_copy()
        registry = original.load(source / 'sources.json')
        reviews = original.load(source / 'batch_reviews.json')
        for number in range(3, 16):
            path = source / f'batch_{number:02}.json'
            items = original.load(path)
            for item in items:
                item['item_type'] = 'same_question_style'
            path.write_text(json.dumps(items), encoding='utf-8')
            reviews['batches'][number-1]['content_sha256'] = original.batch_fingerprint(items, registry)
        (source / 'batch_reviews.json').write_text(json.dumps(reviews), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'reasoning diversity'):
            reddit.build(source)

    def test_future_review_date_is_rejected(self):
        source = self.source_copy()
        path = source / 'batch_reviews.json'
        reviews = original.load(path)
        reviews['batches'][0]['reviewed_at'] = '2099-01-01'
        path.write_text(json.dumps(reviews), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'newer than release'):
            reddit.build(source)

    def test_count_quota_bilingual_and_provenance(self):
        questions, manifest, report = reddit.build()
        self.assertEqual(len(questions), 150)
        self.assertEqual(Counter(str(q['domain_id']) for q in questions), reddit.ALLOCATION)
        floors = {d: 150 * w // 100 for d, w in original.WEIGHTS.items()}
        rank = sorted(floors, key=lambda d: (-(150 * original.WEIGHTS[d] % 100), int(d)))
        for d in rank[:150 - sum(floors.values())]:
            floors[d] += 1
        self.assertEqual(floors, reddit.ALLOCATION)
        self.assertEqual(manifest['bank_id'], 'reddit-2026')
        self.assertEqual(len(report['batches']), 15)
        for q in questions:
            self.assertTrue(q['q_en'] and q['exp_en'])
            self.assertTrue(q['discussion_sources'])
            self.assertFalse(q['editorial_review']['independent_validation'])
            self.assertTrue(all('reddit.com' not in ref['url'] for ref in q['references']))
            for key in 'abcd':
                self.assertTrue(q[key] and q[key + '_en'] and q['opt_' + key + '_exp'])

    def test_original_fifty_still_matches_frozen_outputs(self):
        original.write_outputs(check=True)

    def test_no_exact_duplicates_or_id_collisions_with_existing_banks(self):
        questions = reddit.build()[0]
        for name in ['questions.json', 'questions-classic.json', 'questions-original-2026.json']:
            old = original.load(original.ROOT / name)
            self.assertFalse({q['id'] for q in questions} & {q['id'] for q in old})
            for key in ['q', 'q_en']:
                self.assertFalse({q[key].strip().casefold() for q in questions} &
                                 {q.get(key, '').strip().casefold() for q in old})

    def source_copy(self):
        directory = tempfile.TemporaryDirectory(prefix='.reddit-bank-test-', dir=original.ROOT)
        self.addCleanup(directory.cleanup)
        source = Path(directory.name) / 'source'
        shutil.copytree(reddit.SOURCE, source)
        return source

    def test_discussion_changes_invalidate_reviews(self):
        source = self.source_copy()
        path = source / 'sources.json'
        registry = original.load(path)
        registry['discussions']['diligence']['published_at'] = '2000-01-01'
        path.write_text(json.dumps(registry), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'stale editorial review'):
            reddit.build(source)

    def test_missing_inspiration_rejected_even_after_rehash(self):
        source = self.source_copy()
        path = source / 'batch_01.json'
        items = original.load(path)
        items[0]['inspiration'] = []
        path.write_text(json.dumps(items), encoding='utf-8')
        reviews_path = source / 'batch_reviews.json'
        reviews = original.load(reviews_path)
        reviews['batches'][0]['content_sha256'] = original.batch_fingerprint(items, original.load(source / 'sources.json'))
        reviews_path.write_text(json.dumps(reviews), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'missing discussion provenance'):
            reddit.build(source)

    def test_output_sync_check_is_read_only(self):
        with tempfile.TemporaryDirectory(prefix='.reddit-bank-test-', dir=original.ROOT) as directory:
            root = Path(directory)
            reddit.write_outputs(root=root)
            reddit.write_outputs(root=root, check=True)
            path = root / 'dist_static' / 'questions-reddit-2026.json'
            path.write_text('[]', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Stale or missing'):
                reddit.write_outputs(root=root, check=True)
            self.assertEqual(path.read_text(), '[]')

    def test_all_batch_reviews_are_required(self):
        source = self.source_copy()
        path = source / 'batch_reviews.json'
        data = original.load(path)
        data['batches'].pop()
        path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'review count'):
            reddit.build(source)


if __name__ == '__main__':
    unittest.main()
