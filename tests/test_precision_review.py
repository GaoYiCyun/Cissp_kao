import copy
import unittest
from scripts import update_all_stores as builder
from scripts.precision_review import apply_reviews


class PrecisionReviewTests(unittest.TestCase):
    def test_targeted_changes_keep_answer_keys_and_provenance(self):
        before, _ = builder.build(apply_precision=False)
        after, _ = builder.build()
        old = {q['id']:q for q in before}
        changed = [q for q in after if q.get('precision_review')]
        self.assertEqual({q['id'] for q in changed}, {523,993,1117,1150,1224})
        for q in changed:
            self.assertEqual(q['ans'],old[q['id']]['ans'])
            self.assertNotEqual(q['content_hash'],old[q['id']]['content_hash'])
            self.assertEqual(q['detailed_exp'],q['exp'])
            self.assertFalse(q['precision_review']['independent_validation'])
        self.assertIn('不會阻止腳本執行',next(q['exp'] for q in changed if q['id']==1224))
        self.assertEqual(next(q['a'] for q in changed if q['id']==993),'較長的密碼最短使用期限')

    def test_stale_source_fails_closed(self):
        questions,_ = builder.build(apply_precision=False)
        questions = copy.deepcopy(questions)
        next(q for q in questions if q['id']==993)['q'] += ' changed'
        with self.assertRaisesRegex(ValueError,'changed since precision review'):
            apply_reviews(questions,builder.CONTENT/'precision_reviews.json',builder.digest)

    def test_untouched_questions_are_not_promoted(self):
        before,_ = builder.build(apply_precision=False)
        after,_ = builder.build()
        for old,new in zip(before,after):
            if not new.get('precision_review'): self.assertEqual(old,new)


if __name__ == '__main__': unittest.main()
