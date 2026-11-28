const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Core = require('../quiz-core.js');
const read = name => JSON.parse(fs.readFileSync(path.join(__dirname, '..', name), 'utf8'));

test('bank configuration preserves legacy storage and isolates original progress', () => {
  assert.equal(Core.bankConfig('official').prefix, 'official_cissp');
  assert.equal(Core.bankConfig('classic').prefix, 'cissp');
  assert.equal(Core.bankConfig('original-2026').prefix, 'original_2026_cissp');
  assert.deepEqual(Core.bankConfig('original-2026').files,
    ['questions-original-2026.json', 'bank-manifest-original-2026.json']);
  assert.equal(Core.bankConfig('../unsafe').id, 'official');
});

test('bank-tagged backups cannot cross banks', () => {
  assert.throws(() => Core.assertBackupBank({bankId: 'original-2026'}, 'official'));
  assert.throws(() => Core.assertBackupBank({bankId: 'official'}, 'original-2026'));
  assert.throws(() => Core.assertBackupBank({}, 'original-2026'));
  assert.doesNotThrow(() => Core.assertBackupBank({bankId: 'original-2026'}, 'original-2026'));
  assert.doesNotThrow(() => Core.assertBackupBank({}, 'classic'));
});

test('all original questions remain bilingual and correctly keyed after shuffling', () => {
  const questions = read('questions-original-2026.json');
  assert.equal(questions.length, 50);
  assert.ok(Core.validateBank(questions, read('bank-manifest-original-2026.json')));
  for (const q of questions) {
    for (const random of [() => 0, () => 0.5, () => 0.99]) {
      const shuffled = Core.prepareQuestion(q, random);
      const oldKey = q.ans.toLowerCase(), newKey = shuffled.ans.toLowerCase();
      assert.equal(shuffled[newKey], q[oldKey]);
      assert.equal(shuffled[newKey + '_en'], q[oldKey + '_en']);
      assert.equal(shuffled['opt_' + newKey + '_exp'], q['opt_' + oldKey + '_exp']);
      for (const key of 'abcd') {
        const old = shuffled.option_ids[key].split(':')[1].toLowerCase();
        assert.equal(shuffled[key + '_en'], q[old + '_en']);
        assert.equal(shuffled['opt_' + key + '_exp'], q['opt_' + old + '_exp']);
      }
    }
  }
});

test('editorial references escape content and reject non-HTTPS URLs', () => {
  const q = {outline_version: '2024', editorial_review: {batch: 1, reviewed_at: '2026-10-17'},
    references: [
      {title: '<script>x</script>', url: 'javascript:alert(1)', section: 'test'},
      {title: 'Reference', url: 'https://example.org/?q="bad"', section: '<unsafe>'}
    ]};
  const html = Core.editorialNote(q);
  assert.ok(!html.includes('<script>'));
  assert.ok(!html.includes('javascript:'));
  assert.ok(html.includes('&lt;unsafe&gt;'));
  assert.ok(html.includes('rel="noopener noreferrer"'));
});

test('review report covers five complete batches and only new questions', () => {
  const report = read('review-data-original-2026.json');
  assert.equal(report.items.length, 50);
  assert.equal(report.batches.length, 5);
  assert.ok(report.items.every(row => row.original === null));
  assert.deepEqual(report.domain_counts, {'1':8,'2':5,'3':7,'4':7,'5':6,'6':6,'7':6,'8':5});
});
