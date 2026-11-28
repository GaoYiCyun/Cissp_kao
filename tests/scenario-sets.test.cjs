const test = require('node:test');
const assert = require('node:assert');
const Core = require('../quiz-core.js');

test('expandScenarioSets', async (t) => {
  await t.test('抽到題組任一題時，整組題目會連續出現，且依序排列', () => {
    const pool = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 3 },
      { id: 2, scenario_group: 'S1', scenario_index: 2, scenario_size: 3 },
      { id: 3, scenario_group: 'S1', scenario_index: 3, scenario_size: 3 },
      { id: 4 },
      { id: 5 }
    ];
    // Selected only id 2
    const selected = [{ id: 2, scenario_group: 'S1', scenario_index: 2, scenario_size: 3 }, { id: 4 }, { id: 5 }];
    const expanded = Core.expandScenarioSets(selected, pool, 3);
    
    assert.strictEqual(expanded.length, 3);
    assert.strictEqual(expanded[0].id, 1);
    assert.strictEqual(expanded[1].id, 2);
    assert.strictEqual(expanded[2].id, 3);
    // Since targetCount is 3, 4 and 5 should be trimmed.
  });

  await t.test('同一題不會重複出現', () => {
    const pool = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 2 },
      { id: 2, scenario_group: 'S1', scenario_index: 2, scenario_size: 2 },
      { id: 3 }
    ];
    // Selected both id 1 and id 2
    const selected = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 2 },
      { id: 3 },
      { id: 2, scenario_group: 'S1', scenario_index: 2, scenario_size: 2 }
    ];
    const expanded = Core.expandScenarioSets(selected, pool, 3);
    
    assert.strictEqual(expanded.length, 3);
    assert.strictEqual(expanded[0].id, 1);
    assert.strictEqual(expanded[1].id, 2);
    assert.strictEqual(expanded[2].id, 3);
  });

  await t.test('總題數不超過 targetCount + 4', () => {
    const pool = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 5 },
      { id: 2, scenario_group: 'S1', scenario_index: 2, scenario_size: 5 },
      { id: 3, scenario_group: 'S1', scenario_index: 3, scenario_size: 5 },
      { id: 4, scenario_group: 'S1', scenario_index: 4, scenario_size: 5 },
      { id: 5, scenario_group: 'S1', scenario_index: 5, scenario_size: 5 },
      { id: 6, scenario_group: 'S6', scenario_index: 1, scenario_size: 5 },
      { id: 7, scenario_group: 'S6', scenario_index: 2, scenario_size: 5 },
      { id: 8, scenario_group: 'S6', scenario_index: 3, scenario_size: 5 },
      { id: 9, scenario_group: 'S6', scenario_index: 4, scenario_size: 5 },
      { id: 10, scenario_group: 'S6', scenario_index: 5, scenario_size: 5 },
    ];
    // Target is 5, selected 1 from S1 and 1 from S6
    const selected = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 5 },
      { id: 6, scenario_group: 'S6', scenario_index: 1, scenario_size: 5 }
    ];
    const expanded = Core.expandScenarioSets(selected, pool, 5);
    
    // Expanded would initially be 1-5, 6-10 (10 questions).
    // Target is 5. targetCount + 4 = 9.
    // We trim scenario groups from the end until length <= 9.
    // It should trim the second group S6 (length becomes 5).
    assert.strictEqual(expanded.length, 5);
    assert.strictEqual(expanded[0].id, 1);
  });

  await t.test('組內有題目被篩選排除時，整組都不會出現', () => {
    const pool = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 3 },
      { id: 3, scenario_group: 'S1', scenario_index: 3, scenario_size: 3 },
      { id: 4 }
    ];
    // Notice id 2 is missing from pool (filtered out)
    const selected = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 3 },
      { id: 4 }
    ];
    const expanded = Core.expandScenarioSets(selected, pool, 2);
    
    assert.strictEqual(expanded.length, 1);
    assert.strictEqual(expanded[0].id, 4);
  });

  await t.test('有題組被排除時，會從 pool 補足到 targetCount', () => {
    const pool = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 3 },
      { id: 3, scenario_group: 'S1', scenario_index: 3, scenario_size: 3 }, // id 2 is missing, S1 will be excluded
      { id: 4 },
      { id: 5 },
      { id: 6 },
      { id: 7, scenario_group: 'S7', scenario_index: 1, scenario_size: 2 },
      { id: 8, scenario_group: 'S7', scenario_index: 2, scenario_size: 2 }
    ];
    // Selected includes S1 (which will be excluded) and 4
    const selected = [
      { id: 1, scenario_group: 'S1', scenario_index: 1, scenario_size: 3 },
      { id: 4 }
    ];
    // We want 3 questions. S1 is excluded, so only 4 is selected.
    // It should backfill with 5 and 6.
    const expanded = Core.expandScenarioSets(selected, pool, 3);
    
    assert.strictEqual(expanded.length, 3);
    assert.strictEqual(expanded[0].id, 4);
    assert.strictEqual(expanded[1].id, 5);
    assert.strictEqual(expanded[2].id, 6);
  });
});
