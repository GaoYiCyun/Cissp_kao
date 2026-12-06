(function (root) {
  'use strict';
  const letters = ['A', 'B', 'C', 'D'];
  function bankConfig(value) {
    const id = ['official', 'classic', 'original-2026', 'reddit-2026'].includes(value) ? value : 'official';
    const suffix = id === 'official' ? '' : `-${id}`;
    const editorial = ['original-2026', 'reddit-2026'].includes(id);
    const prefix = id === 'official' ? 'official_cissp' : editorial ? `${id.replaceAll('-', '_')}_cissp` : 'cissp';
    const count = id === 'reddit-2026' ? 150 : id === 'original-2026' ? 50 : null;
    return { id, prefix, editorial, count, report: `review-data${editorial ? suffix : ''}.json`,
      files: [`questions${suffix}.json`, `bank-manifest${suffix}.json`] };
  }
  function assertBackupBank(data, bankId) {
    if ((data.bankId !== undefined && data.bankId !== bankId) ||
        (bankConfig(bankId).editorial && data.bankId === undefined)) {
      throw Error('Backup belongs to another bank or has no bank identity');
    }
  }
  function editorialNote(question) {
    if (!question.editorial_review) return '';
    const review = question.editorial_review;
    const renderLink = ref => {
      let safe = false;
      try { const url = new URL(ref.url); safe = url.protocol === 'https:' && !url.username && !url.password; } catch {}
      return safe ? `<a href="${escape(ref.url)}" target="_blank" rel="noopener noreferrer">${escape(ref.title)}</a> (${escape(ref.section)})` : escape(ref.title);
    };
    const links = (question.references || []).map(renderLink).join('<br>');
    const discussions = (question.discussion_sources || []).map(ref =>
      `${renderLink({...ref, section: `貼文日期 ${ref.published_at}`})}<br>${escape(ref.note)}`).join('<br>');
    return `<p class="source-note">原創情境題・適用 ${escape(question.outline_version)} 考綱・來源查證 ${escape(review.reviewed_at)}<br>第 ${escape(review.batch)} 批（每批 10 題）AI 編輯複審；非官方試題、非人工專家驗證或獨立盲測。<br>答案查證來源：<br>${links}</p>${discussions ? `<details class="source-note"><summary>Reddit 討論啟發（不是答案依據或題目轉載）</summary>${discussions}</details>` : ''}`;
  }
  const domainKey = value => String(value).match(/(?:Domain\s*)?([1-8])/)?.[1] || '1';
  function shuffle(items, random = Math.random) {
    const result = [...items];
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }
  function prepareQuestion(question, random = Math.random) {
    const order = question.shuffle_safe === true ? shuffle(letters, random) : [...letters];
    const mapping = Object.fromEntries(order.map((old, index) => [old, letters[index]]));
    const render = text => String(text || '').replace(/\{\{option:([A-D])\}\}/g, (_, old) => mapping[old]);
    const result = { ...question, ans: mapping[question.ans], option_ids: {} };
    order.forEach((old, i) => {
      const key = letters[i].toLowerCase();
      result[key] = question[old.toLowerCase()];
      result[`${key}_en`] = question[`${old.toLowerCase()}_en`] || '';
      result[`opt_${key}_exp`] = render(question[`opt_${old.toLowerCase()}_exp`]);
      result.option_ids[key] = `${question.id}:${old}`;
    });
    result.exp = render(question.exp);
    result.detailed_exp = render(question.detailed_exp);
    return result;
  }
  function number(value) { return Number.isSafeInteger(value) && value >= 0 ? value : 0; }
  function normalizeStats(saved, today) {
    saved = saved && typeof saved === 'object' && !Array.isArray(saved) ? saved : {};
    const stats = { totalAnswered: number(saved.totalAnswered), totalCorrect: number(saved.totalCorrect),
      todayAnswered: number(saved.todayAnswered), todayCorrect: number(saved.todayCorrect),
      todayDate: typeof saved.todayDate === 'string' ? saved.todayDate : today,
      streak: number(saved.streak), lastDate: typeof saved.lastDate === 'string' ? saved.lastDate : '',
      domainStats: {}, dailyHistory: {}, modes: {} };
    for (const [key, row] of Object.entries(saved.domainStats || {})) {
      const dest = stats.domainStats[domainKey(key)] ||= { answered: 0, correct: 0 };
      dest.answered += number(row?.answered);
      dest.correct += Math.min(number(row?.correct), number(row?.answered));
    }
    for (const [key, row] of Object.entries(saved.dailyHistory || {})) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(key)) stats.dailyHistory[key] = {
        answered: number(row?.answered), correct: Math.min(number(row?.correct), number(row?.answered)) };
    }
    for (const mode of ['instant', 'exam', 'sim']) {
      const row = saved.modes?.[mode];
      stats.modes[mode] = { answered: number(row?.answered), correct: Math.min(number(row?.correct), number(row?.answered)) };
    }
    stats.totalCorrect = Math.min(stats.totalCorrect, stats.totalAnswered);
    stats.todayCorrect = Math.min(stats.todayCorrect, stats.todayAnswered);
    if (stats.todayDate !== today) Object.assign(stats, { todayDate: today, todayAnswered: 0, todayCorrect: 0 });
    if ((Date.parse(today) - Date.parse(stats.lastDate)) / 86400000 > 1) stats.streak = 0;
    return stats;
  }
  function validateCoverage(data) {
    if (!data || typeof data !== 'object' || Array.isArray(data)) throw Error('Invalid coverage');
    for (const [id, row] of Object.entries(data)) {
      if (!/^[1-9]\d*$/.test(id) || !Number.isSafeInteger(Number(id)) || !row ||
          !/^[a-f0-9]{64}$/.test(row.hash) || !Number.isSafeInteger(row.count) || row.count < 0) throw Error('Invalid coverage row');
    }
    return data;
  }
  function completionCount(q, coverage) {
    const row = coverage[q.id];
    return row?.hash === q.content_hash && Number.isSafeInteger(row.count) && row.count >= 0 ? row.count : 0;
  }
  function coveragePool(pool, coverage) {
    const level = pool.length ? Math.min(...pool.map(q => completionCount(q, coverage))) : 0;
    return {round: level + 1, total: pool.length,
      unseen: pool.filter(q => completionCount(q, coverage) === 0).length,
      eligible: pool.filter(q => completionCount(q, coverage) === level)};
  }
  function recordCompletion(coverage, q, expectedCount) {
    return {...coverage, [q.id]: {hash: q.content_hash,
      count: Math.max(completionCount(q, coverage), expectedCount + 1)}};
  }
  function parseBackup(data) {
    if (!data || typeof data !== 'object' || Array.isArray(data) || (data.version !== undefined && data.version !== 2)) throw Error('Unsupported backup');
    const ids = value => Array.isArray(value) && value.every(x => Number.isSafeInteger(x) && x > 0);
    if (!ids(data.mistakes) || !ids(data.bookmarks)) throw Error('Invalid question IDs');
    if (data.mistakeRecords !== undefined && (!Array.isArray(data.mistakeRecords) || data.mistakeRecords.some(r => !r || !Number.isSafeInteger(r.id) || r.id < 1 || !/^\d{4}-\d{2}-\d{2}$/.test(r.date) || !Number.isFinite(r.timestamp)))) throw Error('Invalid mistake records');
    const stats = data.stats;
    if (!stats || typeof stats !== 'object' || Array.isArray(stats)) throw Error('Invalid statistics');
    for (const key of ['totalAnswered', 'totalCorrect', 'todayAnswered', 'todayCorrect', 'streak']) {
      if (!Number.isSafeInteger(stats[key]) || stats[key] < 0) throw Error('Invalid count');
    }
    if (stats.totalCorrect > stats.totalAnswered || stats.todayCorrect > stats.todayAnswered) throw Error('Invalid accuracy');
    for (const key of ['domainStats', 'dailyHistory', 'modes']) {
      if (stats[key] === undefined) continue;
      if (!stats[key] || typeof stats[key] !== 'object' || Array.isArray(stats[key])) throw Error('Invalid breakdown');
      for (const row of Object.values(stats[key])) {
        if (!row || !Number.isSafeInteger(row.answered) || !Number.isSafeInteger(row.correct) || row.correct < 0 || row.answered < row.correct) throw Error('Invalid breakdown count');
      }
    }
    if (data.sessions !== undefined && (!Array.isArray(data.sessions) || data.sessions.some(row =>
      !row || typeof row !== 'object' || Array.isArray(row) || !Number.isFinite(row.endedAt) ||
      ![row.total, row.answered, row.correct].every(n => Number.isSafeInteger(n) && n >= 0) ||
      row.correct > row.answered || row.answered > row.total))) throw Error('Invalid sessions');
    return { mistakes: [...new Set(data.mistakes)], bookmarks: [...new Set(data.bookmarks)], mistakeRecords: data.mistakeRecords || [], stats,
      ...(data.sessions !== undefined ? {sessions: data.sessions} : {}),
      ...(data.coverage !== undefined ? {coverage: validateCoverage(data.coverage)} : {}) };
  }
  function validateBank(questions, manifest) {
    if (!Array.isArray(questions) || !questions.length || !manifest || typeof manifest.version !== 'string' ||
        manifest.published_questions !== questions.length || !manifest.question_hashes ||
        typeof manifest.aliases !== 'object' || !manifest.aliases || Array.isArray(manifest.aliases)) throw Error('Invalid bank manifest');
    const ids = new Set();
    for (const q of questions) {
      if (!q || !Number.isSafeInteger(q.id) || q.id < 1 || ids.has(q.id) || !letters.includes(q.ans) ||
          ['q','a','b','c','d'].some(k=>typeof q[k] !== 'string' || !q[k].trim()) ||
          !/^[a-f0-9]{64}$/.test(q.content_hash) || manifest.question_hashes[String(q.id)] !== q.content_hash) throw Error('Invalid or mixed bank version');
      ids.add(q.id);
    }
    if (Object.keys(manifest.question_hashes).length !== ids.size) throw Error('Unexpected manifest IDs');
    return true;
  }
  function migrateProgress(data, aliases = {}, activeIds = []) {
    const active = new Set(activeIds);
    const resolve = id => {
      const seen = new Set();
      let next = id;
      while (Object.hasOwn(aliases, String(next))) {
        if (seen.has(next)) throw Error('Cyclic question aliases');
        seen.add(next);
        next = aliases[String(next)];
        if (!Number.isSafeInteger(next) || next < 1) throw Error('Invalid alias target');
      }
      return active.has(next) ? next : id;
    };
    const records = new Map();
    for (const row of data.mistakeRecords || []) {
      const id = resolve(row.id);
      if (!records.has(id) || row.timestamp > records.get(id).timestamp) records.set(id, {...row, id});
    }
    return {...data, mistakes: [...new Set(data.mistakes.map(resolve))],
      bookmarks: [...new Set(data.bookmarks.map(resolve))], mistakeRecords: [...records.values()]};
  }
  function writeStorage(storage, entries) {
    const previous = entries.map(([key]) => [key, storage.getItem(key)]);
    try { for (const [key, value] of entries) storage.setItem(key, JSON.stringify(value)); }
    catch (error) {
      for (const [key, value] of previous) {
        try { if (value === null) storage.removeItem(key); else storage.setItem(key, value); }
        catch { /* Storage can remain unavailable; preserve the original failure. */ }
      }
      throw error;
    }
  }
  function escape(text) {
    return String(text || '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }
  function format(text) { return escape(text).replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>'); }
  
  function expandScenarioSets(selected, pool, targetCount, allowPartial = false) {
    // 1. Collect required info
    const poolGroupMap = new Map();
    for (const q of pool) {
      if (q.scenario_group) {
        if (!poolGroupMap.has(q.scenario_group)) {
          poolGroupMap.set(q.scenario_group, []);
        }
        poolGroupMap.get(q.scenario_group).push(q);
      }
    }
    
    // Sort pool items by scenario_index just in case
    for (const groupItems of poolGroupMap.values()) {
      groupItems.sort((a, b) => (a.scenario_index || 0) - (b.scenario_index || 0));
    }

    const processedGroups = new Set();
    const excludedGroups = new Set();
    let expanded = [];

    // 2. Expand selected
    for (const q of selected) {
      if (q.scenario_group) {
        if (processedGroups.has(q.scenario_group) || excludedGroups.has(q.scenario_group)) {
          continue; // Already processed or excluded
        }
        
        const groupItems = poolGroupMap.get(q.scenario_group) || [];
        if (!allowPartial && groupItems.length < (q.scenario_size || groupItems.length + 1)) {
          // If the number of items in pool is less than the original scenario size,
          // it means some questions were excluded by filters. Exclude the entire group.
          excludedGroups.add(q.scenario_group);
          continue;
        }
        
        // Add all items in the group to expanded list
        expanded.push(...groupItems);
        processedGroups.add(q.scenario_group);
      } else {
        expanded.push(q);
      }
    }

    // 3. Trim non-scenario questions from the end if we exceed targetCount
    let currentLength = expanded.length;
    while (currentLength > targetCount) {
      let lastNonScenarioIdx = -1;
      for (let i = expanded.length - 1; i >= 0; i--) {
        if (!expanded[i].scenario_group) {
          lastNonScenarioIdx = i;
          break;
        }
      }
      if (lastNonScenarioIdx !== -1) {
        expanded.splice(lastNonScenarioIdx, 1);
        currentLength--;
      } else {
        break; // No more non-scenario questions to trim
      }
    }

    // 4. If we still exceed targetCount + 4, trim scenario groups from the end
    while (expanded.length > targetCount + 4) {
      const lastGroup = expanded[expanded.length - 1].scenario_group;
      expanded = expanded.filter(q => q.scenario_group !== lastGroup);
    }

    // 5. If we have less than targetCount, backfill from pool
    if (expanded.length < targetCount) {
      const usedIds = new Set(expanded.map(q => q.id));
      
      // First try to fill with non-scenario questions from pool
      for (const q of pool) {
        if (expanded.length >= targetCount) break;
        if (!q.scenario_group && !usedIds.has(q.id)) {
          expanded.push(q);
          usedIds.add(q.id);
        }
      }
      
      // If still not enough, try to fill with scenario groups
      if (expanded.length < targetCount) {
        for (const [groupName, groupItems] of poolGroupMap.entries()) {
          if (expanded.length >= targetCount) break;
          if (processedGroups.has(groupName) || excludedGroups.has(groupName)) continue;
          
          // Check if group is fully in pool
          const firstItem = groupItems[0];
          if (!allowPartial && groupItems.length < (firstItem.scenario_size || groupItems.length + 1)) {
            continue; // Group is partial, skip
          }
          
          if (expanded.length + groupItems.length <= targetCount + 4) {
            expanded.push(...groupItems);
            processedGroups.add(groupName);
            for (const item of groupItems) usedIds.add(item.id);
          }
        }
      }
    }

    return expanded;
  }

  function scoreSession(list, answers) {
    const items = Array.isArray(list) ? list : [];
    const ansMap = answers && typeof answers === 'object' ? answers : {};
    let answered = 0;
    let unanswered = 0;
    let correct = 0;
    let wrong = 0;
    const byDomain = {};
    const wrongIds = [];
    const unansweredIds = [];

    for (const q of items) {
      const dk = domainKey(q.domain || 'Domain 1');
      if (!byDomain[dk]) byDomain[dk] = { answered: 0, correct: 0, unanswered: 0 };
      const userAns = ansMap[q.id];
      if (letters.includes(userAns)) {
        answered++;
        byDomain[dk].answered++;
        if (userAns === q.ans) {
          correct++;
          byDomain[dk].correct++;
        } else {
          wrong++;
          wrongIds.push(q.id);
        }
      } else {
        unanswered++;
        byDomain[dk].unanswered++;
        unansweredIds.push(q.id);
      }
    }

    const total = items.length;
    const pct = answered > 0 ? Math.round((correct / answered) * 100) : 0;
    return { total, answered, unanswered, correct, wrong, pct, byDomain, wrongIds, unansweredIds };
  }

  function examTimeLimitSec(count) { return Math.round(count * 72); }

  function passTendency({answered, pct}) {
    if (answered < 25) return {level: 'insufficient', label: '作答題數不足，無法推估'};
    if (pct >= 75) return {level: 'likely', label: '推估：通過傾向'};
    if (pct >= 65) return {level: 'borderline', label: '推估：臨界，需加強'};
    return {level: 'unlikely', label: '推估：未達通過傾向'};
  }

  function timeInsights(list, answers, timesMs) {
    const answered = list.filter(q => letters.includes(answers[q.id]));
    const seconds = q => (timesMs[q.id] || 0) / 1000;
    const total = answered.reduce((sum, q) => sum + seconds(q), 0);
    const avgSec = answered.length ? Math.round(total / answered.length) : 0;
    return {avgSec, totalSec: Math.round(total),
      slowIds: answered.filter(q => seconds(q) >= 120 && seconds(q) >= 2 * avgSec)
        .sort((a, b) => seconds(b) - seconds(a)).map(q => q.id),
      rushedWrongIds: answered.filter(q => answers[q.id] !== q.ans && seconds(q) < 20).map(q => q.id)};
  }

  function sessionRecord({mode, list, answers, timesMs, durationSec, timeLimitSec, timedOut, endedAt}) {
    const {total, answered, correct, pct, byDomain} = scoreSession(list, answers);
    const {avgSec} = timeInsights(list, answers, timesMs);
    return {endedAt, mode, total, answered, correct, pct, durationSec, timeLimitSec, timedOut, avgSec,
      byDomain: Object.fromEntries(Object.entries(byDomain).map(([key, row]) =>
        [key, {answered: row.answered, correct: row.correct}]))};
  }

  function weakDomains(domainStats, weights) {
    return Object.entries(weights).map(([domainKey, weight]) => {
      const {answered, correct} = domainStats[domainKey] || {answered: 0, correct: 0};
      const accuracy = answered ? correct / answered : 0;
      const insufficient = answered < 10;
      return {domainKey, weight, answered, correct, accuracy, insufficient,
        priority: insufficient ? 0 : weight * (1 - accuracy)};
    }).sort((a, b) => Number(a.insufficient) - Number(b.insufficient) || b.priority - a.priority);
  }

  function addSessionToHistory(history, record, max = 50) {
    return [record, ...history].slice(0, max);
  }

  const api = { validateCoverage, completionCount, coveragePool, recordCompletion, bankConfig, assertBackupBank, editorialNote, shuffle, prepareQuestion, domainKey, normalizeStats, parseBackup, validateBank, migrateProgress, writeStorage, escape, format, expandScenarioSets, scoreSession,
    examTimeLimitSec, passTendency, timeInsights, sessionRecord, weakDomains, addSessionToHistory };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.QuizCore = api;
})(globalThis);
