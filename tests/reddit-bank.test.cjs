const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Core = require('../quiz-core.js');
const read = name => JSON.parse(fs.readFileSync(path.join(__dirname, '..', name), 'utf8'));

test('reddit bank config and backups are isolated from all existing banks', () => {
  const config = Core.bankConfig('reddit-2026');
  assert.equal(config.count, 150);
  assert.equal(config.editorial, true);
  assert.equal(config.prefix, 'reddit_2026_cissp');
  assert.equal(config.report, 'review-data-reddit-2026.json');
  assert.throws(() => Core.assertBackupBank({}, config.id));
  for (const other of ['official', 'classic', 'original-2026']) {
    assert.notEqual(config.prefix, Core.bankConfig(other).prefix);
    assert.throws(() => Core.assertBackupBank({bankId: other}, config.id));
    assert.throws(() => Core.assertBackupBank({bankId: config.id}, other));
  }
  assert.doesNotThrow(() => Core.assertBackupBank({bankId: config.id}, config.id));
});

test('one hundred fifty questions preserve every bilingual choice and explanation through shuffling', () => {
  const qs = read('questions-reddit-2026.json');
  assert.equal(qs.length, 150);
  Core.validateBank(qs, read('bank-manifest-reddit-2026.json'));
  for (const q of qs) {
    for (const random of [() => 0, () => 0.5, () => 0.999]) {
      const shuffled = Core.prepareQuestion(q, random);
      assert.equal(shuffled[shuffled.ans.toLowerCase()], q[q.ans.toLowerCase()]);
      for (const key of 'abcd') {
        const old = shuffled.option_ids[key].split(':')[1].toLowerCase();
        assert.equal(shuffled[key + '_en'], q[old + '_en']);
        assert.equal(shuffled['opt_' + key + '_exp'], q['opt_' + old + '_exp']);
      }
      assert.deepEqual(shuffled.discussion_sources, q.discussion_sources);
    }
  }
});

test('discussion provenance is labelled separately and safely escaped', () => {
  const q = read('questions-reddit-2026.json')[0];
  const html = Core.editorialNote(q);
  assert.match(html, /答案查證來源/);
  assert.match(html, /不是答案依據或題目轉載/);
  assert.match(html, /2026-06-18/);
  q.discussion_sources = [{title: '<img src=x onerror=alert(1)>', url: 'javascript:alert(1)',
    published_at: '<script>x</script>', note: '<script>x</script>'}];
  const unsafe = Core.editorialNote(q);
  assert.ok(!unsafe.includes('javascript:'));
  assert.ok(!unsafe.includes('<img'));
  assert.ok(!unsafe.includes('<script>'));
});

test('static pages expose the new bank and all deployment assets are synced', () => {
  for (const filename of ['index.html', 'script.js', 'quiz-core.js', 'styles.css', 'review.html', 'review.js', 'review.css',
    'questions-reddit-2026.json', 'bank-manifest-reddit-2026.json', 'review-data-reddit-2026.json']) {
    assert.deepEqual(fs.readFileSync(path.join(__dirname, '..', filename)),
      fs.readFileSync(path.join(__dirname, '..', 'dist_static', filename)), filename);
  }
  for (const filename of ['index.html', 'review.html']) {
    assert.match(fs.readFileSync(path.join(__dirname, '..', filename), 'utf8'), /value="reddit-2026"/);
  }
});
