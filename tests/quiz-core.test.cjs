const { test } = require('node:test');
const assert = require('node:assert/strict');
const Core = require('../quiz-core.js');
const bank = require('../questions.json');

test('coverage exhausts a round before repeats and shares progress across filters', () => {
  const pool = bank.slice(0, 5);
  let saved = {};
  for (let i = 0; i < pool.length; i++) {
    const state = Core.coveragePool(pool, saved);
    assert.equal(state.round, 1);
    assert.equal(state.eligible.length, pool.length - i);
    assert.equal(state.eligible[0].id, pool[i].id);
    saved = Core.recordCompletion(saved, pool[i], 0);
  }
  assert.equal(Core.coveragePool(pool, saved).round, 2);
  assert.equal(Core.coveragePool(pool, saved).unseen, 0);
  assert.equal(Core.coveragePool(pool, saved).eligible.length, 5);
  saved = Core.recordCompletion(saved, pool[0], 1);
  assert.equal(Core.coveragePool(pool, saved).eligible.length, 4);
  assert.equal(Core.coveragePool(pool.slice(0, 1), saved).round, 3);
});

test('coverage detects new/changed questions and stale submissions do not double-count', () => {
  const q = bank[0];
  let saved = Core.recordCompletion({}, q, 0);
  saved = Core.recordCompletion(saved, q, 0);
  assert.equal(Core.completionCount(q, saved), 1);
  const changed = {...q, content_hash: 'f'.repeat(64)};
  assert.equal(Core.completionCount(changed, saved), 0);
  assert.deepEqual(Core.coveragePool([q, bank[1]], saved).eligible, [bank[1]]);
  assert.equal(Core.coveragePool([], saved).eligible.length, 0);
  assert.throws(() => Core.validateCoverage({'1': {hash: q.content_hash, count: -1}}));
  assert.throws(() => Core.validateCoverage([]));
  assert.deepEqual(Core.validateCoverage(saved), saved);
});

test('partly completed scenarios retain remaining questions and context', () => {
  const remaining = [2, 3].map(id => ({id, scenario_group: 's', scenario_size: 3, scenario_index: id, q: 'Full context'}));
  assert.deepEqual(Core.expandScenarioSets([remaining[0]], remaining, 2, true), remaining);
  assert.deepEqual(Core.expandScenarioSets([remaining[0]], remaining, 2), []);
});

test('shuffle preserves answer text, bilingual options and explanation references', () => {
  const q = {id:1, a:'one', b:'two', c:'three', d:'four', a_en:'ONE', ans:'A',
    exp:'Answer {{option:A}}', opt_a_exp:'Choose {{option:A}}', shuffle_safe:true};
  const shuffled = Core.prepareQuestion(q, () => 0);
  assert.equal(shuffled.ans, 'D');
  assert.equal(shuffled.d, 'one');
  assert.equal(shuffled.d_en, 'ONE');
  assert.equal(shuffled.exp, 'Answer D');
  assert.equal(shuffled.opt_d_exp, 'Choose D');
  assert.equal(shuffled.option_ids.d, '1:A');
  assert.equal(q.ans, 'A');
});
test('unresolved and position-dependent choices retain canonical order', () => {
  const q = {a:'one', b:'two', c:'three', d:'all above', ans:'A', exp:'Answer A'};
  assert.equal(Core.prepareQuestion(q, () => 0).ans, 'A');
});
test('all published items preserve correct option through permutations', () => {
  for (const q of bank) for (const rng of [() => 0, () => .49, () => .999]) {
    const result = Core.prepareQuestion(q, rng);
    assert.equal(result[result.ans.toLowerCase()], q[q.ans.toLowerCase()], `Q${q.id}`);
    assert.ok(!/\{\{option:/.test(result.exp), `unrendered Q${q.id}`);
  }
});
test('legacy Domain 7 labels merge without losing counts', () => {
  const s = Core.normalizeStats({domainStats:{'Domain 7: 安全維運':{answered:2,correct:1},
    'Domain 7: 安全營運':{answered:3,correct:2}}}, '2026-09-11');
  assert.deepEqual(s.domainStats['7'], {answered:5,correct:3});
});
test('new day clears daily counters and broken streak', () => {
  const s = Core.normalizeStats({todayDate:'2026-09-08',todayAnswered:4,todayCorrect:2,lastDate:'2026-09-08',streak:3}, '2026-09-11');
  assert.equal(s.streak,0); assert.equal(s.todayAnswered,0);
});
test('backup schema validates before any caller writes', () => {
  const valid = {version:2,mistakes:[1,1],bookmarks:[2],stats:{totalAnswered:2,totalCorrect:1,todayAnswered:0,todayCorrect:0,streak:0}};
  assert.deepEqual(Core.parseBackup(valid).mistakes,[1]);
  for (const bad of [{...valid,version:3},{...valid,mistakes:['1']},{...valid,stats:{...valid.stats,totalCorrect:3}},
    {...valid,stats:{...valid.stats,modes:{exam:{answered:-1,correct:0}}}}]) assert.throws(() => Core.parseBackup(bad));
});
test('explanation formatting never renders injected HTML', () => {
  assert.equal(Core.format('**test**\n<img src=x onerror=alert(1)>'), '<strong>test</strong><br>&lt;img src=x onerror=alert(1)&gt;');
});
test('alias migration merges duplicate records and preserves excluded IDs', () => {
  const data={mistakes:[1,2,90],bookmarks:[1,2],mistakeRecords:[{id:1,timestamp:10,date:'2026-09-10'},{id:2,timestamp:20,date:'2026-09-11'}]};
  const migrated=Core.migrateProgress(data,{'1':2,'2':3},[3]);
  assert.deepEqual(migrated.mistakes,[3,90]);
  assert.deepEqual(migrated.bookmarks,[3]);
  assert.deepEqual(migrated.mistakeRecords,[{id:3,timestamp:20,date:'2026-09-11'}]);
  assert.deepEqual(Core.migrateProgress(migrated,{'1':2,'2':3},[3]),migrated);
  assert.throws(()=>Core.migrateProgress(data,{'1':2,'2':1},[3]));
});
test('storage transaction rolls back an intermediate failure', () => {
  const values=new Map([['a','original']]); let fail=true;
  const storage={getItem:k=>values.get(k)??null, removeItem:k=>values.delete(k),setItem:(k,v)=>{if(k==='b'&&fail){fail=false;throw Error('quota');}values.set(k,v);}};
  assert.throws(()=>Core.writeStorage(storage,[['a',1],['b',2]]));
  assert.equal(values.get('a'),'original'); assert.equal(values.has('b'),false);
});
test('same-length stale bank and duplicate IDs fail version validation', () => {
  const q={id:1,q:'Question',a:'A',b:'B',c:'C',d:'D',ans:'A',content_hash:'a'.repeat(64)};
  const manifest={version:'release',published_questions:1,aliases:{},question_hashes:{'1':q.content_hash}};
  assert.equal(Core.validateBank([q],manifest),true);
  assert.throws(()=>Core.validateBank([{...q,content_hash:'b'.repeat(64)}],manifest));
  assert.throws(()=>Core.validateBank([q,q],{...manifest,published_questions:2}));
  assert.throws(()=>Core.validateBank([{...q,id:0}],manifest));
});

test('scoreSession scores answered questions only and tracks order and domains', () => {
  const list = [
    { id: 101, ans: 'A', domain: 'Domain 1: 安全與風險管理' },
    { id: 102, ans: 'B', domain: 'Domain 1: 安全與風險管理' },
    { id: 103, ans: 'C', domain: 'Domain 2: 資產安全' },
    { id: 104, ans: 'D', domain: 'Domain 3: 安全架構與工程' }
  ];

  const partial = Core.scoreSession(list, { 101: 'A', 103: 'B' });
  assert.equal(partial.total, 4);
  assert.equal(partial.answered, 2);
  assert.equal(partial.unanswered, 2);
  assert.equal(partial.correct, 1);
  assert.equal(partial.wrong, 1);
  assert.equal(partial.pct, 50);
  assert.deepEqual(partial.wrongIds, [103]);
  assert.deepEqual(partial.unansweredIds, [102, 104]);
  assert.deepEqual(partial.byDomain, {
    '1': { answered: 1, correct: 1, unanswered: 1 },
    '2': { answered: 1, correct: 0, unanswered: 0 },
    '3': { answered: 0, correct: 0, unanswered: 1 }
  });

  const noneAnswered = Core.scoreSession(list, {});
  assert.equal(noneAnswered.total, 4);
  assert.equal(noneAnswered.answered, 0);
  assert.equal(noneAnswered.unanswered, 4);
  assert.equal(noneAnswered.correct, 0);
  assert.equal(noneAnswered.wrong, 0);
  assert.equal(noneAnswered.pct, 0);
  assert.deepEqual(noneAnswered.wrongIds, []);
  assert.deepEqual(noneAnswered.unansweredIds, [101, 102, 103, 104]);

  const allCorrect = Core.scoreSession(list, { 101: 'A', 102: 'B', 103: 'C', 104: 'D' });
  assert.equal(allCorrect.answered, 4);
  assert.equal(allCorrect.unanswered, 0);
  assert.equal(allCorrect.correct, 4);
  assert.equal(allCorrect.wrong, 0);
  assert.equal(allCorrect.pct, 100);
  assert.deepEqual(allCorrect.wrongIds, []);
  assert.deepEqual(allCorrect.unansweredIds, []);

  const invalidValues = Core.scoreSession(list, { 101: '', 102: 'E', 103: undefined, 104: 'D' });
  assert.equal(invalidValues.answered, 1);
  assert.equal(invalidValues.unanswered, 3);
  assert.equal(invalidValues.correct, 1);
  assert.equal(invalidValues.wrong, 0);
  assert.equal(invalidValues.pct, 100);
  assert.deepEqual(invalidValues.unansweredIds, [101, 102, 103]);
  assert.deepEqual(invalidValues.byDomain, {
    '1': { answered: 0, correct: 0, unanswered: 2 },
    '2': { answered: 0, correct: 0, unanswered: 1 },
    '3': { answered: 1, correct: 1, unanswered: 0 }
  });

  const orderAndDefaultDomain = Core.scoreSession(
    [{ id: 30, ans: 'A' }, { id: 10, ans: 'B', domain: 'Domain 7: 安全營運' }, { id: 20, ans: 'C', domain: 'Domain 1' }],
    { 30: 'D', 10: 'A', 20: 'C' }
  );
  assert.equal(orderAndDefaultDomain.pct, 33);
  assert.deepEqual(orderAndDefaultDomain.wrongIds, [30, 10]);
  assert.deepEqual(orderAndDefaultDomain.byDomain, {
    '1': { answered: 2, correct: 1, unanswered: 0 },
    '7': { answered: 1, correct: 0, unanswered: 0 }
  });
});
