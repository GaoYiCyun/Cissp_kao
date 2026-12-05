/**
 * CISSP Practice Hub - Static Single-Page Application (SPA) Engine
 * LocalStorage Persistence, Quiz Engine & Interactive ABCD Option Bars
 */

document.addEventListener('DOMContentLoaded', () => {
  const Core = window.QuizCore;
  let quizFinished = true;
  let bankReady = false;
  let bankManifest = {aliases: {}, version: null};
  function readSaved(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
  }
  function savedIds(key) {
    const value = readSaved(key, []);
    return Array.isArray(value) ? [...new Set(value.filter(id => Number.isSafeInteger(id) && id > 0))] : [];
  }
  function availableIds(ids) {
    if (!bankReady) return ids;
    const available = new Set(allQuestions.map(q => q.id));
    return ids.filter(id => available.has(id));
  }

  /* ==========================================
     1. LOCALSTORAGE PERSISTENCE ENGINE
     ========================================== */
  const bankConfig = Core.bankConfig(new URLSearchParams(location.search).get('bank') || localStorage.getItem('cissp_bank_source'));
  const currentBank = bankConfig.id;
  const reviewBankLink = document.getElementById('reviewBankLink');
  if (reviewBankLink && bankConfig.editorial) {
    reviewBankLink.href = `review.html?bank=${currentBank}`;
    reviewBankLink.textContent = `${currentBank === 'reddit-2026' ? 'Reddit 啟發原創' : '原創'} ${bankConfig.count} 題審查與來源（每頁 10 題，會顯示答案）`;
  }
  const setupBank = document.getElementById('setupBank');
  if (setupBank) {
    setupBank.value = currentBank;
    setupBank.addEventListener('change', () => {
      localStorage.setItem('cissp_bank_source', setupBank.value);
      const url = new URL(location.href);
      url.searchParams.set('bank', setupBank.value);
      location.href = url.href;
    });
  }

  const Storage = {
    get KEY_MISTAKES() { return `${bankConfig.prefix}_mistakes`; },
    get KEY_MISTAKE_RECORDS() { return `${bankConfig.prefix}_mistake_records`; },
    get KEY_BOOKMARKS() { return `${bankConfig.prefix}_bookmarks`; },
    get KEY_STATS() { return `${bankConfig.prefix}_stats`; },
    get KEY_BANK_VERSION() { return `${bankConfig.prefix}_bank_version`; },
    get KEY_COVERAGE() { return `${bankConfig.prefix}_coverage`; },
    get KEY_SESSIONS() { return `${bankConfig.prefix}_sessions`; },
    getSessions() {
      const rows = readSaved(this.KEY_SESSIONS, []);
      return Array.isArray(rows) ? rows : [];
    },

    getTodayDateStr() {
      const d = new Date();
      const year = d.getFullYear();
      const month = String(d.getMonth() + 1).padStart(2, '0');
      const day = String(d.getDate()).padStart(2, '0');
      return `${year}-${month}-${day}`;
    },

    getMistakes() {
      return availableIds(savedIds(this.KEY_MISTAKES));
    },
    getMistakeRecords() {
      const rows = readSaved(this.KEY_MISTAKE_RECORDS, []);
      return Array.isArray(rows) ? rows.filter(r => r && Number.isSafeInteger(r.id) && typeof r.date === 'string') : [];
    },
    saveMistakes(list, records = null) {
      const active = new Set(allQuestions.map(q => q.id));
      list = [...new Set([...savedIds(this.KEY_MISTAKES).filter(id => !active.has(id)), ...list])];
      localStorage.setItem(this.KEY_MISTAKES, JSON.stringify(list));
      if (records) {
        localStorage.setItem(this.KEY_MISTAKE_RECORDS, JSON.stringify(records));
      }
      updateBadges();
    },
    getTodayMistakes() {
      const today = this.getTodayDateStr();
      const records = this.getMistakeRecords();
      const todayIds = records.filter(r => r.date === today).map(r => r.id);
      const activeMistakes = this.getMistakes();
      return activeMistakes.filter(id => todayIds.includes(id));
    },
    addMistake(id) {
      const list = this.getMistakes();
      const records = this.getMistakeRecords();
      const today = this.getTodayDateStr();

      if (!list.includes(id)) {
        list.push(id);
      }
      const existingIdx = records.findIndex(r => r.id === id);
      if (existingIdx >= 0) {
        records[existingIdx].date = today;
        records[existingIdx].timestamp = Date.now();
      } else {
        records.push({ id, date: today, timestamp: Date.now() });
      }

      this.saveMistakes(list, records);
    },
    removeMistake(id) {
      let list = this.getMistakes();
      let records = this.getMistakeRecords();
      list = list.filter(item => item !== id);
      records = records.filter(item => item.id !== id);
      this.saveMistakes(list, records);
    },

    getBookmarks() {
      return availableIds(savedIds(this.KEY_BOOKMARKS));
    },
    saveBookmarks(list) {
      const active = new Set(allQuestions.map(q => q.id));
      list = [...new Set([...savedIds(this.KEY_BOOKMARKS).filter(id => !active.has(id)), ...list])];
      localStorage.setItem(this.KEY_BOOKMARKS, JSON.stringify(list));
      updateBadges();
    },
    toggleBookmark(id) {
      let list = this.getBookmarks();
      if (list.includes(id)) {
        list = list.filter(item => item !== id);
        showToast('已取消收藏該題目');
      } else {
        list.push(id);
        showToast('⭐ 已新增至收藏庫');
      }
      this.saveBookmarks(list);
      return list.includes(id);
    },

    getStats() {
      const today = this.getTodayDateStr();
      const def = {
        totalAnswered: 0,
        totalCorrect: 0,
        todayAnswered: 0,
        todayCorrect: 0,
        todayDate: today,
        streak: 0,
        lastDate: today,
        domainStats: {},
        dailyHistory: {}
      };
      const saved = Core.normalizeStats(readSaved(this.KEY_STATS, null), today);
      if (!saved) return def;

      if (saved.todayDate !== today) {
        saved.todayDate = today;
        saved.todayAnswered = 0;
        saved.todayCorrect = 0;
      }
      if (!saved.domainStats) saved.domainStats = {};
      if (!saved.dailyHistory) saved.dailyHistory = {};
      return saved;
    },
    saveStats(stats) {
      localStorage.setItem(this.KEY_STATS, JSON.stringify(stats));
      renderStatsOverview();
    },
    resetStats() {
      const today = this.getTodayDateStr();
      const resetData = {
        totalAnswered: 0,
        totalCorrect: 0,
        todayAnswered: 0,
        todayCorrect: 0,
        todayDate: today,
        streak: 0,
        lastDate: today,
        domainStats: {},
        dailyHistory: {}
      };
      this.saveStats(resetData);
    },
    recordAnswer(domain, isCorrect) {
      domain = Core.domainKey(domain);
      const stats = this.getStats();
      const today = this.getTodayDateStr();

      stats.totalAnswered += 1;
      if (isCorrect) stats.totalCorrect += 1;

      if (stats.todayDate !== today) {
        stats.todayDate = today;
        stats.todayAnswered = 0;
        stats.todayCorrect = 0;
      }
      stats.todayAnswered += 1;
      if (isCorrect) stats.todayCorrect += 1;

      if (stats.lastDate !== today) {
        const consecutive = (Date.parse(today) - Date.parse(stats.lastDate)) / 86400000 === 1;
        stats.streak = consecutive ? (stats.streak || 0) + 1 : 1;
        stats.lastDate = today;
      }

      if (!stats.streak) stats.streak = 1;
      const modeStats = stats.modes[quizMode] ||= { answered: 0, correct: 0 };
      modeStats.answered++;
      if (isCorrect) modeStats.correct++;
      if (!stats.domainStats[domain]) {
        stats.domainStats[domain] = { answered: 0, correct: 0 };
      }
      stats.domainStats[domain].answered += 1;
      if (isCorrect) stats.domainStats[domain].correct += 1;

      if (!stats.dailyHistory[today]) {
        stats.dailyHistory[today] = { answered: 0, correct: 0 };
      }
      stats.dailyHistory[today].answered += 1;
      if (isCorrect) stats.dailyHistory[today].correct += 1;

      this.saveStats(stats);
    }
  };

  /* ==========================================
     2. GLOBAL STATE
     ========================================== */
  let allQuestions = [];
  let currentQuizList = [];
  let currentIdx = 0;
  let currentAnswers = {};
  const domainWeights = {1: 16, 2: 10, 3: 13, 4: 13, 5: 13, 6: 12, 7: 13, 8: 10};
  let quizMode = 'instant';
  let quizTimer = null;
  let secondsElapsed = 0;
  let startedAt = 0;
  let timeLimitSec = 0;
  let timedOut = false;
  let timesMs = {};
  let questionStartedAt = null;
  let englishOnly = false;
  let isEnVisible = false;
  let currentMistakesTimeFilter = 'all'; // 'all' or 'today'
  let lastSessionWrongQuestions = [];

  /* ==========================================
     3. DOM ELEMENTS
     ========================================== */
  const viewPanels = document.querySelectorAll('.view-panel');
  const navBtns = document.querySelectorAll('.nav-btn[data-view]');
  const mistakeBadge = document.getElementById('mistakeBadge');
  const bookmarkBadge = document.getElementById('bookmarkBadge');

  const setupDomain = document.getElementById('setupDomain');
  const setupQuality = document.getElementById('setupQuality');
  
  if (setupQuality) {
    if (bankConfig.editorial) {
      setupQuality.innerHTML = '<option value="approved">原創題：已完成 AI 編輯複審，非獨立正確率驗證</option>';
    } else if (currentBank === 'classic') {
      setupQuality.innerHTML = '<option value="approved">嚴格模式：僅使用 QA 通過題目</option><option value="all">完整練習：包含尚待人工複核題目</option>';
    } else {
      setupQuality.innerHTML = '<option value="approved">標準練習：排除需要原書附圖的題目</option><option value="all">完整練習：包含需要原書附圖的題目</option>';
    }
  }
  
  if (setupDomain && currentBank !== 'official') {
    const optgroups = setupDomain.querySelectorAll('optgroup');
    optgroups.forEach(group => {
      if (group.label.includes('Practice Tests') || group.label.includes('全真模擬測驗')) {
        group.remove();
      }
    });
  }
  const qualityPoolSummary = document.getElementById('qualityPoolSummary');
  const questionBankCount = document.getElementById('questionBankCount');
  const answerModeCards = document.querySelectorAll('.mode-card');
  const countBtns = document.querySelectorAll('#countOptions .pill-btn');
  const startQuizBtn = document.getElementById('startQuizBtn');
  const practiceMistakesBtn = document.getElementById('practiceMistakesBtn');
  const practiceTodayMistakesBtn = document.getElementById('practiceTodayMistakesBtn');
  const cardTodayMistakes = document.getElementById('cardTodayMistakes');

  // Quiz Room Elements
  const currentQuestionNum = document.getElementById('currentQuestionNum');
  const totalQuestionsNum = document.getElementById('totalQuestionsNum');
  const currentDomainTag = document.getElementById('currentDomainTag');
  const currentQualityTag = document.getElementById('currentQualityTag');
  const quizProgressFill = document.getElementById('quizProgressFill');
  const questionPrompt = document.getElementById('questionPrompt');
  const questionEnPrompt = document.getElementById('questionEnPrompt');
  const optionsContainer = document.getElementById('optionsContainer');
  const explanationBox = document.getElementById('explanationBox');
  const expResultText = document.getElementById('expResultText');
  const expBodyText = document.getElementById('expBodyText');
  const toggleEnBtn = document.getElementById('toggleEnBtn');
  const bookmarkToggleBtn = document.getElementById('bookmarkToggleBtn');
  const copyQuestionBtn = document.getElementById('copyQuestionBtn');
  const quizTimerText = document.getElementById('quizTimerText');

  const prevQuestionBtn = document.getElementById('prevQuestionBtn');
  const nextQuestionBtn = document.getElementById('nextQuestionBtn');
  const submitExamBtn = document.getElementById('submitExamBtn');
  const showExpBtn = document.getElementById('showExpBtn');

  // Floating Dock Elements
  const quizFloatingDock = document.getElementById('quizFloatingDock');
  const dockPrevBtn = document.getElementById('dockPrevBtn');
  const dockNextBtn = document.getElementById('dockNextBtn');
  const dockNextText = document.getElementById('dockNextText');
  const dockCurText = document.getElementById('dockCurText');
  const dockScorePill = document.getElementById('dockScorePill');
  const dockOptBtns = document.querySelectorAll('.dock-opt-btn');

  // Result Elements
  const resultScoreVal = document.getElementById('resultScoreVal');
  const resultSubText = document.getElementById('resultSubText');
  const resultDomainBreakdown = document.getElementById('resultDomainBreakdown');
  const restartQuizBtn = document.getElementById('restartQuizBtn');
  const reviewExamQuestionsBtn = document.getElementById('reviewExamQuestionsBtn');
  const examReviewFilterGroup = document.getElementById('examReviewFilterGroup');
  const retrySessionWrongBtn = document.getElementById('retrySessionWrongBtn');
  const examReviewEmpty = document.getElementById('examReviewEmpty');

  // Mistakes Tab Elements
  const tabAllMistakes = document.getElementById('tabAllMistakes');
  const tabTodayMistakes = document.getElementById('tabTodayMistakes');

  // Analytics Reset
  const resetStatsBtn = document.getElementById('resetStatsBtn');

  // Backup Modal
  const backupBtn = document.getElementById('backupBtn');
  const backupModal = document.getElementById('backupModal');
  const closeBackupModalBtn = document.getElementById('closeBackupModal');
  const exportProgressBtn = document.getElementById('exportProgressBtn');
  const importFileInput = document.getElementById('importFileInput');

  /* ==========================================
     4. LOAD QUESTIONS & INITIALIZE
     ========================================== */
  const filesToLoad = bankConfig.files;

  Promise.all(filesToLoad.map(url => fetch(url, {cache: 'no-cache'})
    .then(res => { if (!res.ok) throw Error('Question bank unavailable'); return res.json(); })))
    .then(([data, manifest]) => {
      Core.validateBank(data, manifest);
      bankManifest = manifest;
      if (!Array.isArray(data) || !data.length || data.some(q => !Number.isSafeInteger(q.id) || !['A','B','C','D'].includes(q.ans) || ['q','a','b','c','d'].some(k => typeof q[k] !== 'string' || !q[k]))) throw Error('Invalid question bank');
      allQuestions = data.map(question => ({
        ...question,
        content_status: question.content_status || 'provisional',
        quality_flags: Array.isArray(question.quality_flags) ? question.quality_flags : []
      }));
      const migrated = Core.migrateProgress({mistakes: savedIds(Storage.KEY_MISTAKES), bookmarks: savedIds(Storage.KEY_BOOKMARKS), mistakeRecords: Storage.getMistakeRecords()}, bankManifest.aliases, allQuestions.map(q => q.id));
      try {
        Core.writeStorage(localStorage, [[Storage.KEY_MISTAKES, migrated.mistakes], [Storage.KEY_BOOKMARKS, migrated.bookmarks], [Storage.KEY_MISTAKE_RECORDS, migrated.mistakeRecords], [Storage.KEY_BANK_VERSION, bankManifest.version]]);
      } catch { showToast('無法儲存題號遷移，請檢查瀏覽器儲存空間並匯出備份。'); }
      bankReady = true;
      if (startQuizBtn) startQuizBtn.disabled = false;
      const approvedCount = allQuestions.filter(question => question.content_status === 'approved').length;
      if (questionBankCount) questionBankCount.textContent = allQuestions.length.toLocaleString('zh-TW');
      if (qualityPoolSummary) {
        if (bankConfig.editorial) {
          const origin = currentBank === 'reddit-2026' ? 'Reddit 學習討論啟發，不是貼文題目轉載；' : '';
          qualityPoolSummary.textContent = `${origin}原創 ${allQuestions.length} 題；D1～D8：${Object.values(manifest.domain_counts).join('／')} 題。依官方權重採最大餘數法分配整數題數，非精確百分比。適用 ${manifest.outline.version} 考綱，${manifest.outline.next_effective_date} 新考綱需另行檢視。AI 複審不是正確率保證。`;
        } else if (currentBank === 'classic') {
          qualityPoolSummary.textContent = `QA 通過 ${approvedCount.toLocaleString('zh-TW')} 題；完整練習 ${allQuestions.length.toLocaleString('zh-TW')} 題`;
        } else {
          const officialCount = allQuestions.filter(q => q.source_bank === 'official-practice-tests-3rd').length;
          const missingCount = allQuestions.filter(q => Array.isArray(q.quality_flags) && q.quality_flags.includes('figure_missing')).length;
          const supp2024Count = allQuestions.filter(q => q.source_bank === 'supplemental-2024-outline').length;
          const aiPracticeCount = allQuestions.filter(q => q.source_bank === 'supplemental-ai-practice').length;
          
          let parts = [];
          if (officialCount > 0) {
            let offText = `官方題本 ${officialCount.toLocaleString('zh-TW')} 題`;
            if (missingCount > 0) {
              offText += `（其中 ${missingCount.toLocaleString('zh-TW')} 題需原書附圖）`;
            }
            parts.push(offText);
          }
          if (supp2024Count > 0) {
            parts.push(`2024 補充題 ${supp2024Count.toLocaleString('zh-TW')} 題`);
          }
          if (aiPracticeCount > 0) {
            parts.push(`AI 模擬題 ${aiPracticeCount.toLocaleString('zh-TW')} 題`);
          }
          qualityPoolSummary.textContent = parts.join(' ＋ ');
        }
      }
      const inactive = savedIds(Storage.KEY_MISTAKES).filter(id => !allQuestions.some(q => q.id === id)).length + savedIds(Storage.KEY_BOOKMARKS).filter(id => !allQuestions.some(q => q.id === id)).length;
      if (inactive && qualityPoolSummary) qualityPoolSummary.textContent += ` 有 ${inactive} 筆舊收藏／錯題已停用，仍保留於備份。`;
      updateBadges();
      renderStatsOverview();
      showToast(`✨ 成功載入 ${allQuestions.length} 題 CISSP 精選題庫！`);
    })
    .catch(err => {
      console.error('Failed to load questions.json', err);
      bankReady = false;
      if (startQuizBtn) startQuizBtn.disabled = true;
      if (qualityPoolSummary) qualityPoolSummary.textContent = '題庫載入失敗或版本不一致，請重新整理；本機請重新執行靜態建置。';
      showToast('⚠️ 載入題庫失敗，請確認網頁環境');
    });

  function updateBadges() {
    const mistakes = Storage.getMistakes();
    const todayMistakes = Storage.getTodayMistakes();
    const bookmarks = Storage.getBookmarks();

    if (mistakeBadge) mistakeBadge.textContent = mistakes.length;
    if (bookmarkBadge) bookmarkBadge.textContent = bookmarks.length;

    const mistakeCountText = document.getElementById('mistakeCountText');
    if (mistakeCountText) mistakeCountText.textContent = mistakes.length;

    const todayMistakeCountText = document.getElementById('todayMistakeCountText');
    if (todayMistakeCountText) todayMistakeCountText.textContent = todayMistakes.length;

    const tabCountAll = document.getElementById('tabCountAll');
    if (tabCountAll) tabCountAll.textContent = mistakes.length;

    const tabCountToday = document.getElementById('tabCountToday');
    if (tabCountToday) tabCountToday.textContent = todayMistakes.length;
  }

  function renderStatsOverview() {
    renderCoverage();
    const stats = Storage.getStats();
    const mistakes = Storage.getMistakes();
    const todayMistakes = Storage.getTodayMistakes();

    const statTodayAccuracy = document.getElementById('statTodayAccuracy');
    const statTodayCount = document.getElementById('statTodayCount');
    if (statTodayAccuracy) {
      if (stats.todayAnswered > 0) {
        const todayPct = Math.round((stats.todayCorrect / stats.todayAnswered) * 100);
        statTodayAccuracy.textContent = `${todayPct}% (${stats.todayCorrect}/${stats.todayAnswered})`;
      } else {
        statTodayAccuracy.textContent = '尚未作答';
      }
    }
    if (statTodayCount) {
      statTodayCount.textContent = `今日已練 ${stats.todayAnswered || 0} 題 (答對 ${stats.todayCorrect || 0} 題)`;
    }

    const statTodayMistakeCount = document.getElementById('statTodayMistakeCount');
    const statTodayMistakeTag = document.getElementById('statTodayMistakeTag');
    if (statTodayMistakeCount) statTodayMistakeCount.textContent = `${todayMistakes.length} 題`;
    if (statTodayMistakeTag) statTodayMistakeTag.textContent = `${todayMistakes.length} 題`;

    const statStreak = document.getElementById('statStreak');
    const statAccuracy = document.getElementById('statAccuracy');
    const statTotalAnswered = document.getElementById('statTotalAnswered');
    const statMistakeCount = document.getElementById('statMistakeCount');

    if (statStreak) statStreak.textContent = `${stats.streak || 0} 天`;
    if (statTotalAnswered) statTotalAnswered.textContent = `總計 ${stats.totalAnswered || 0} 題`;
    if (statMistakeCount) statMistakeCount.textContent = `${mistakes.length} 題`;

    if (statAccuracy) {
      const pct = stats.totalAnswered > 0 ? Math.round((stats.totalCorrect / stats.totalAnswered) * 100) : 0;
      statAccuracy.textContent = `${pct}% (${stats.totalCorrect || 0}/${stats.totalAnswered || 0})`;
    }
  }

  /* ==========================================
     5. VIEW SWITCHING LOGIC
     ========================================== */
  function switchView(viewId) {
    if (viewId !== 'quiz-room' && quizTimer) {
      pauseQuestionTime();
      clearInterval(quizTimer);
      quizTimer = null;
    }
    viewPanels.forEach(p => p.classList.remove('active'));
    navBtns.forEach(b => b.classList.remove('active'));

    const targetPanel = document.getElementById(`view-${viewId}`);
    if (targetPanel) targetPanel.classList.add('active');

    const targetNav = document.querySelector(`.nav-btn[data-view="${viewId}"]`);
    if (targetNav) targetNav.classList.add('active');

    if (viewId === 'quiz-room') {
      if (quizFloatingDock) quizFloatingDock.style.display = 'block';
    } else {
      if (quizFloatingDock) quizFloatingDock.style.display = 'none';
    }

    if (viewId === 'mistakes') renderMistakesView();
    if (viewId === 'bookmarks') renderBookmarksView();
    if (viewId === 'analytics') renderAnalyticsView();
  }

  navBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const viewId = btn.getAttribute('data-view');
      if (quizTimer && quizMode === 'sim') {
        if (checkTimeout()) return;
        const leave = confirm('離開仿真模考將放棄本次作答，確定離開？');
        if (checkTimeout() || !leave) return;
      }
      switchView(viewId);
    });
  });

  /* ==========================================
     6. QUIZ SETUP & ENGINE
     ========================================== */
  let selectedCount = bankConfig.count || 10;
  if (bankConfig.editorial) {
    countBtns.forEach(btn => {
      const count = Number(btn.dataset.count);
      btn.classList.toggle('active', count === selectedCount);
      btn.disabled = count > bankConfig.count;
    });
  }
  answerModeCards.forEach(card => {
    const input = card.querySelector('input[name="answerMode"]');
    if (!input) return;
    input.addEventListener('change', () => {
      answerModeCards.forEach(item => item.classList.remove('active'));
      card.classList.add('active');
      document.getElementById('simOptions').hidden = input.value !== 'sim';
    });
  });

  countBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      countBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      selectedCount = parseInt(btn.getAttribute('data-count'), 10);
    });
  });

  if (startQuizBtn) {
    startQuizBtn.addEventListener('click', () => {
      const domainVal = setupDomain.value;
      startQuiz(domainVal, selectedCount, document.querySelector('input[name="answerMode"]:checked').value);
    });
  }

  if (practiceMistakesBtn) {
    practiceMistakesBtn.addEventListener('click', () => {
      const mistakes = Storage.getMistakes();
      if (mistakes.length === 0) {
        showToast('🎉 目前沒有錯題紀錄！太棒了！');
        return;
      }
      const filtered = allQuestions.filter(q => mistakes.includes(q.id));
      startQuizCustomList(filtered, 'instant', '錯題重刷專區');
    });
  }

  if (practiceTodayMistakesBtn) {
    practiceTodayMistakesBtn.addEventListener('click', () => {
      const todayMistakes = Storage.getTodayMistakes();
      if (todayMistakes.length === 0) {
        showToast('🎉 今日尚未產生任何錯題！太棒了！');
        return;
      }
      const filtered = allQuestions.filter(q => todayMistakes.includes(q.id));
      startQuizCustomList(filtered, 'instant', '⚡ 今日錯題特訓專區');
    });
  }

  if (cardTodayMistakes) {
    cardTodayMistakes.addEventListener('click', () => {
      const todayMistakes = Storage.getTodayMistakes();
      if (todayMistakes.length === 0) {
        showToast('🎉 今日目前沒有錯題紀錄！繼續保持！');
        return;
      }
      currentMistakesTimeFilter = 'today';
      if (tabAllMistakes) tabAllMistakes.classList.remove('active');
      if (tabTodayMistakes) tabTodayMistakes.classList.add('active');
      switchView('mistakes');
    });
  }

  let sessionCoverage = new Map();
  function readCoverage() {
    return Core.validateCoverage(readSaved(Storage.KEY_COVERAGE, {}));
  }
  function filteredPool(domainFilter) {
    let pool = allQuestions;
    const qualityFilter = setupQuality ? setupQuality.value : 'approved';
    if (qualityFilter === 'approved') {
      pool = pool.filter(q => q.content_status === 'approved');
    }
    if (domainFilter !== 'ALL') {
      pool = domainFilter.startsWith('Practice Test')
        ? pool.filter(q => q.practice_test === domainFilter)
        : pool.filter(q => q.domain && q.domain.includes(domainFilter));
    }

    return pool;
  }
  function renderCoverage() {
    const el = document.getElementById('coverageStatus');
    if (!el || !bankReady) return;
    try {
      const state = Core.coveragePool(filteredPool(setupDomain.value), readCoverage());
      el.textContent = `目前篩選共 ${state.total} 題｜第 ${state.round} 輪剩餘 ${state.eligible.length} 題｜從追蹤開始尚未作答 ${state.unseen} 題`;
    } catch { el.textContent = '無法讀取逐題紀錄，請檢查瀏覽器儲存空間。'; }
  }
  setupDomain.addEventListener('change', renderCoverage);
  setupQuality?.addEventListener('change', renderCoverage);
  window.addEventListener('storage', renderCoverage);
  function markCompleted(q) {
    if (!sessionCoverage.has(q.id)) return;
    try {
      const next = Core.recordCompletion(readCoverage(), q, sessionCoverage.get(q.id));
      localStorage.setItem(Storage.KEY_COVERAGE, JSON.stringify(next));
      sessionCoverage.delete(q.id);
      renderCoverage();
    } catch { showToast('逐題進度儲存失敗；下次可能重複出題，請檢查瀏覽器儲存空間。'); }
  }
  function startQuiz(domainFilter, count, mode) {
    let coverage;
    try {
      coverage = readCoverage();
      if (mode !== 'sim') localStorage.setItem(Storage.KEY_COVERAGE, JSON.stringify(coverage));
    } catch { showToast('無法儲存逐題進度，暫不開始一般練習。'); return; }
    const pool = Core.coveragePool(filteredPool(domainFilter), coverage).eligible;
    if (pool.length === 0) {
      showToast('⚠️ 該領域目前無對應題目');
      return;
    }

    const selectedList = mode !== 'instant' && domainFilter === 'ALL'
      ? selectWeightedExamQuestions(pool, count)
      : fisherYatesShuffle(pool).slice(0, count);

    const expandedList = Core.expandScenarioSets(selectedList, fisherYatesShuffle(pool), Math.min(count, pool.length), true);
    if (mode === 'sim') {
      const minutes = Core.examTimeLimitSec(expandedList.length) / 60;
      if (!confirm(`仿真模考：${expandedList.length} 題、限時 ${minutes} 分鐘，開始後不能回上一題、不能跳題，時間到自動交卷。確定開始？`)) return;
    }

    if (expandedList.length < count) {
      showToast(`本輪剩餘題目優先，本次出 ${expandedList.length} 題，不以已做題補滿。`);
    }
    startQuizCustomList(expandedList, mode, domainFilter === 'ALL' ? '全領域測驗' : domainFilter);
    sessionCoverage = new Map(expandedList.map(q => [q.id, Core.completionCount(q, coverage)]));
  }

  function fisherYatesShuffle(items) {
    const shuffled = [...items];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }

  function selectWeightedExamQuestions(pool, count) {
    const targetCount = Math.min(count, pool.length);
    const allocations = Object.entries(domainWeights).map(([domain, weight]) => {
      const exact = (targetCount * weight) / 100;
      return { domain: `Domain ${domain}`, count: Math.floor(exact), remainder: exact % 1 };
    });
    let remaining = targetCount - allocations.reduce((sum, item) => sum + item.count, 0);
    allocations.sort((a, b) => b.remainder - a.remainder);
    for (let i = 0; i < remaining; i++) allocations[i % allocations.length].count++;

    const selected = [];
    const selectedIds = new Set();
    allocations.forEach(({ domain, count: domainCount }) => {
      fisherYatesShuffle(pool.filter(question => question.domain && question.domain.includes(domain)))
        .slice(0, domainCount)
        .forEach(question => {
          selected.push(question);
          selectedIds.add(question.id);
        });
    });

    if (selected.length < targetCount) {
      fisherYatesShuffle(pool.filter(question => !selectedIds.has(question.id)))
        .slice(0, targetCount - selected.length)
        .forEach(question => selected.push(question));
    }
    return fisherYatesShuffle(selected);
  }

  function randomizeQuestionOptions(question) {
    return Core.prepareQuestion(question);
  }

  function formatTime(sec, showHours = false) {
    const hours = showHours && sec > 3600 ? Math.floor(sec / 3600) : 0;
    const minutes = String(Math.floor(sec / 60) - hours * 60).padStart(2, '0');
    return `${hours ? hours + ':' : ''}${minutes}:${String(sec % 60).padStart(2, '0')}`;
  }

  function pauseQuestionTime() {
    if (questionStartedAt === null) return;
    const id = currentQuizList[currentIdx].id;
    const end = timeLimitSec ? Math.min(Date.now(), startedAt + timeLimitSec * 1000) : Date.now();
    timesMs[id] = (timesMs[id] || 0) + Math.max(0, end - questionStartedAt);
    questionStartedAt = null;
  }

  function resumeQuestionTime() {
    if (!quizTimer || quizFinished || document.hidden || questionStartedAt !== null) return;
    if (quizMode !== 'instant' || !currentAnswers[currentQuizList[currentIdx].id]) questionStartedAt = Date.now();
  }

  function checkTimeout() {
    if (!quizTimer || quizFinished || !timeLimitSec || Date.now() < startedAt + timeLimitSec * 1000) return false;
    timedOut = true;
    finishQuiz();
    return true;
  }

  function updateClock(initial = false) {
    if (!timeLimitSec) {
      if (!initial) secondsElapsed++;
      quizTimerText.textContent = formatTime(secondsElapsed);
      quizTimerText.parentElement.classList.remove('time-warning');
      return;
    }
    if (checkTimeout()) return;
    const previous = initial ? timeLimitSec + 1 : timeLimitSec - secondsElapsed;
    secondsElapsed = Math.max(0, Math.floor((Date.now() - startedAt) / 1000));
    const remaining = timeLimitSec - secondsElapsed;
    quizTimerText.textContent = `剩 ${formatTime(remaining, true)}`;
    quizTimerText.parentElement.classList.toggle('time-warning', remaining <= 300);
    for (const limit of [1800, 300]) {
      if (previous > limit && remaining <= limit) showToast(`仿真模考剩餘 ${limit / 60} 分鐘`);
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pauseQuestionTime();
    else if (quizTimer) {
      if (timeLimitSec) updateClock();
      resumeQuestionTime();
    }
  });

  window.addEventListener('beforeunload', event => {
    if (quizTimer && quizMode === 'sim' && !quizFinished) {
      event.preventDefault();
      event.returnValue = '';
    }
  });

  function startQuizCustomList(list, mode, titleLabel) {
    sessionCoverage = new Map();
    if (!list.length) { showToast('此條件沒有可用題目。'); return; }
    quizFinished = false;
    currentQuizList = list.map(randomizeQuestionOptions);
    currentIdx = 0;
    currentAnswers = {};
    quizMode = mode;
    startedAt = Date.now();
    timeLimitSec = mode === 'sim' ? Core.examTimeLimitSec(list.length) : 0;
    timedOut = false;
    timesMs = {};
    questionStartedAt = null;
    secondsElapsed = 0;
    englishOnly = mode === 'sim' && document.getElementById('simEnglishOnly').checked;
    isEnVisible = englishOnly;
    toggleEnBtn.disabled = englishOnly;
    toggleEnBtn.classList.toggle('active', isEnVisible);

    if (quizTimer) clearInterval(quizTimer);
    quizTimer = setInterval(updateClock, 1000);
    updateClock(true);

    switchView('quiz-room');
    loadQuestion(currentIdx);
  }

  /* ==========================================
     7. QUESTION RENDERING & INTERACTIONS
     ========================================== */
  function updateFloatingDock(q) {
    if (!quizFloatingDock) return;

    const total = currentQuizList.length;
    if (dockCurText) dockCurText.textContent = `第 ${currentIdx + 1} / ${total} 題`;

    // Compute instant score
    let c = 0, w = 0;
    currentQuizList.forEach(item => {
      const a = currentAnswers[item.id];
      if (a) {
        if (a === item.ans) c++;
        else w++;
      }
    });

    if (dockScorePill) {
      if (quizMode === 'instant') {
        dockScorePill.textContent = `✅ 對 ${c} · ❌ 錯 ${w}`;
      } else {
        const ansCount = Object.keys(currentAnswers).length;
        dockScorePill.textContent = `已答 ${ansCount} / ${total} 題`;
      }
    }

    // ABCD buttons state
    const savedAns = currentAnswers[q.id];
    dockOptBtns.forEach(btn => {
      const letter = btn.getAttribute('data-letter');
      btn.className = 'dock-opt-btn';

      if (quizMode === 'instant' && savedAns) {
        if (letter === q.ans) btn.classList.add('correct');
        else if (letter === savedAns && savedAns !== q.ans) btn.classList.add('wrong');
      } else if (letter === savedAns) {
        btn.classList.add('selected');
      }
    });

    // Prev / Next button state
    if (dockPrevBtn) dockPrevBtn.disabled = quizMode === 'sim' || currentIdx === 0;
    const isLast = (currentIdx === total - 1);
    if (dockNextText) dockNextText.textContent = isLast ? (quizMode === 'instant' ? '結束練習' : '提交試卷') : '下一題';
  }

  function qualityTagFor(q) {
    if (q.source_bank === 'reddit-2026') return 'Reddit 討論啟發・原創題・非官方試題';
    if (q.source_bank === 'original-2026') return '原創情境題・AI 複審・非官方試題';
    if (q.precision_review) return `精確性修訂 ${q.precision_review.reviewed_at}・非獨立驗證`;
    const isApproved = q.content_status === 'approved';
    const flags = Array.isArray(q.quality_flags) ? q.quality_flags : [];
    if (currentBank === 'classic') {
      return isApproved ? '鴻鵠題庫・QA 通過' : '鴻鵠題庫・待複核';
    } else {
      return flags.includes('figure_missing') ? '原書附圖題・本站未附圖'
        : flags.includes('figure_attached') ? '官方題本・附原書圖'
        : q.source_bank === 'official-practice-tests-3rd' ? (q.practice_test ? `官方題本・${q.practice_test}` : '官方題本')
        : q.source_bank === 'supplemental-2024-outline' ? '補充題・2024 新考點（AI 撰寫）'
        : q.source_bank === 'supplemental-ai-practice' ? '補充題・AI 模擬題'
        : (isApproved ? 'AI 編修・非獨立驗證' : '補充題・待查證');
    }
  }

  function loadQuestion(idx) {
    if (idx < 0 || idx >= currentQuizList.length || checkTimeout()) return;
    if (quizMode === 'sim' && idx < currentIdx) return;
    pauseQuestionTime();
    currentIdx = idx;
    const q = currentQuizList[currentIdx];
    if (!q) return;
    resumeQuestionTime();

    // Progress updates
    if (currentQuestionNum) currentQuestionNum.textContent = idx + 1;
    if (totalQuestionsNum) totalQuestionsNum.textContent = currentQuizList.length;
    if (currentDomainTag) currentDomainTag.textContent = q.domain || 'CISSP 知識領域';
    if (currentQualityTag) {
      const isApproved = q.content_status === 'approved';
      currentQualityTag.textContent = qualityTagFor(q);
      currentQualityTag.classList.toggle('is-provisional', !isApproved);
    }
    const currentScenarioTag = document.getElementById('currentScenarioTag');
    if (currentScenarioTag) {
      if (q.scenario_group) {
        currentScenarioTag.textContent = `題組 ${q.scenario_index}/${q.scenario_size}`;
        currentScenarioTag.style.display = 'inline-block';
      } else {
        currentScenarioTag.style.display = 'none';
      }
    }

    const pct = ((idx + 1) / currentQuizList.length) * 100;
    if (quizProgressFill) quizProgressFill.style.width = `${pct}%`;

    function formatScenario(text, q, isEn) {
      if (!text) return '';
      let html = Core.escape(text);
      if (q.scenario_group) {
        const sTag = isEn ? '[Scenario]' : '【情境】';
        const qTag = isEn ? '[Question]' : '【題目】';
        const summaryText = isEn ? '▶ Expand Scenario (same as previous)' : '▶ 展開情境（同上一題）';
        
        const sIdx = html.indexOf(sTag);
        const qIdx = html.indexOf(qTag);
        if (sIdx !== -1 && qIdx !== -1 && sIdx < qIdx) {
          const scenarioText = html.substring(sIdx, qIdx);
          const rest = html.substring(qIdx);
          if (q.scenario_index > 1) {
            html = html.substring(0, sIdx) + `<details class="scenario-details"><summary>${summaryText}</summary><div class="scenario-text">${scenarioText}</div></details>` + rest;
          } else {
            html = html.substring(0, sIdx) + `<div class="scenario-text">${scenarioText}</div>` + rest;
          }
        }
      }
      return html;
    }

    // Prompt
    const useEnglish = englishOnly && !!q.q_en;
    if (questionPrompt) questionPrompt.innerHTML = `${q.id}. ` + formatScenario(useEnglish ? q.q_en : q.q, q, useEnglish);
    if (questionEnPrompt) {
      questionEnPrompt.innerHTML = formatScenario(q.q_en, q, true);
      questionEnPrompt.style.display = !englishOnly && isEnVisible && q.q_en ? 'block' : 'none';
    }

    // Clear previous figure if any
    const oldFig = document.querySelector('.question-figure');
    if (oldFig) oldFig.remove();

    // Render figure if present
    if (q.image) {
      const img = document.createElement('img');
      img.className = 'question-figure';
      img.setAttribute('alt', '原書附圖');
      img.setAttribute('loading', 'lazy');
      img.setAttribute('src', q.image);
      
      // Image zoom functionality
      img.addEventListener('click', () => {
        const mask = document.createElement('div');
        mask.className = 'image-zoom-mask';
        mask.style.position = 'fixed';
        mask.style.top = '0';
        mask.style.left = '0';
        mask.style.width = '100vw';
        mask.style.height = '100vh';
        mask.style.backgroundColor = 'rgba(0,0,0,0.9)';
        mask.style.zIndex = '99999';
        mask.style.display = 'flex';
        mask.style.alignItems = 'center';
        mask.style.justifyContent = 'center';
        mask.style.cursor = 'zoom-out';
        
        const zoomImg = document.createElement('img');
        zoomImg.setAttribute('src', q.image);
        zoomImg.style.maxWidth = '95%';
        zoomImg.style.maxHeight = '95%';
        zoomImg.style.objectFit = 'contain';
        
        mask.appendChild(zoomImg);
        mask.addEventListener('click', () => mask.remove());
        document.body.appendChild(mask);
      });
      
      // Insert after English prompt
      if (questionEnPrompt && questionEnPrompt.parentNode) {
        questionEnPrompt.parentNode.insertBefore(img, questionEnPrompt.nextSibling);
      }
    }

    // Bookmark state
    const isBookmarked = Storage.getBookmarks().includes(q.id);
    if (bookmarkToggleBtn) {
      bookmarkToggleBtn.classList.toggle('active', isBookmarked);
      bookmarkToggleBtn.innerHTML = `<i class="fa-${isBookmarked ? 'solid' : 'regular'} fa-bookmark"></i> ${isBookmarked ? '已收藏' : '收藏'} <span class="kbd-hint">S</span>`;
    }

    // Options rendering
    const letters = ['A', 'B', 'C', 'D'];
    const keys = ['a', 'b', 'c', 'd'];
    const savedAns = currentAnswers[q.id];

    optionsContainer.innerHTML = keys.map((k, i) => {
      const letter = letters[i];
      const optText = (useEnglish && q[`${k}_en`]) || q[k] || '';
      const isSelected = (savedAns === letter);

      let extraClass = '';
      if (quizMode === 'instant' && savedAns) {
        if (letter === q.ans) extraClass = 'correct';
        else if (isSelected && savedAns !== q.ans) extraClass = 'wrong';
      } else if (isSelected) {
        extraClass = 'selected';
      }

      return `
        <button type="button" class="option-item ${extraClass}" data-letter="${letter}" aria-pressed="${isSelected}" ${quizMode === 'instant' && savedAns ? 'disabled' : ''}>
          <span class="opt-letter">${letter}</span>
          <span class="opt-text">${sanitizeHtml(optText)}${!englishOnly && isEnVisible && q[`${k}_en`] && !sameText(optText, q[`${k}_en`]) ? `<small class="option-en">${sanitizeHtml(q[`${k}_en`])}</small>` : ''}</span>
        </button>
      `;
    }).join('');

    // Bind option click
    optionsContainer.querySelectorAll('.option-item').forEach(el => {
      el.addEventListener('click', () => {
        const selObj = window.getSelection();
        if (selObj && selObj.toString().trim() !== '') {
          if (el.contains(selObj.anchorNode) || el.contains(selObj.focusNode)) {
            return;
          }
        }
        const letter = el.getAttribute('data-letter');
        handleOptionSelect(q, letter);
      });
    });

    // Instant explanation view
    if (quizMode === 'instant' && savedAns) {
      renderInstantExplanation(q, savedAns);
    } else {
      if (explanationBox) explanationBox.style.display = 'none';
      if (showExpBtn) showExpBtn.style.display = 'none';
    }

    // Navigation buttons state
    if (prevQuestionBtn) prevQuestionBtn.disabled = quizMode === 'sim' || idx === 0;
    const isLast = (idx === currentQuizList.length - 1);
    if (nextQuestionBtn) nextQuestionBtn.style.display = isLast ? 'none' : 'inline-flex';
    if (submitExamBtn) {
      submitExamBtn.style.display = !quizFinished ? 'inline-flex' : 'none';
      const submitLabel = quizMode === 'instant'
        ? '結束練習'
        : (isLast ? '提交試卷' : '提前交卷');
      submitExamBtn.innerHTML = `<i class="fa-solid fa-paper-plane"></i> ${submitLabel}`;
    }

    // Update Dock
    updateFloatingDock(q);
  }

  function handleOptionSelect(q, letter) {
    if (quizFinished || checkTimeout() || q !== currentQuizList[currentIdx] || !['A','B','C','D'].includes(letter)) return;
    if (quizMode === 'instant' && currentAnswers[q.id]) {
      return; // Locked in instant mode once answered
    }

    currentAnswers[q.id] = letter;
    const isCorrect = (letter === q.ans);

    // Record stats
    if (quizMode === 'instant') {
      pauseQuestionTime();
      markCompleted(q);
      Storage.recordAnswer(q.domain || 'Domain 1', isCorrect);
    }

    if (quizMode === 'instant' && !isCorrect) {
      Storage.addMistake(q.id);
    }

    if (quizMode === 'instant') {
      loadQuestion(currentIdx);
    } else {
      // Exam mode: update option UI and Dock
      optionsContainer.querySelectorAll('.option-item').forEach(el => {
        el.classList.toggle('selected', el.getAttribute('data-letter') === letter);
        el.setAttribute('aria-pressed', String(el.getAttribute('data-letter') === letter));
      });
      updateFloatingDock(q);
    }
  }

  // Bind Dock ABCD buttons
  dockOptBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const q = currentQuizList[currentIdx];
      if (!q) return;
      const letter = btn.getAttribute('data-letter');
      handleOptionSelect(q, letter);
    });
  });

  if (dockPrevBtn) {
    dockPrevBtn.addEventListener('click', () => {
      if (currentIdx > 0) loadQuestion(currentIdx - 1);
    });
  }

  function advanceQuestion(finishAtEnd) {
    if (quizFinished || checkTimeout()) return;
    if (quizMode === 'sim' && !currentAnswers[currentQuizList[currentIdx].id]) {
      showToast('請先作答再前往下一題');
      return;
    }
    if (currentIdx < currentQuizList.length - 1) loadQuestion(currentIdx + 1);
    else if (finishAtEnd) requestFinishQuiz();
  }
  dockNextBtn?.addEventListener('click', () => advanceQuestion(true));

  function renderInstantExplanation(q, userAns) {
    if (!explanationBox) return;
    explanationBox.style.display = 'block';

    const isCorrect = (userAns === q.ans);
    explanationBox.className = `explanation-box ${isCorrect ? 'correct' : 'wrong'}`;

    if (expResultText) {
      expResultText.innerHTML = isCorrect ?
        `<i class="fa-solid fa-circle-check"></i> 回答正確！太棒了！` :
        `<i class="fa-solid fa-circle-xmark"></i> 回答錯誤！正確答案是 <strong>${q.ans}</strong>`;
    }

    const letters = ['A', 'B', 'C', 'D'];
    const keys = ['a', 'b', 'c', 'd'];

    const optExpsHtml = keys.map((k, i) => {
      const letter = letters[i];
      const optExp = q[`opt_${k}_exp`];
      const isAns = (letter === q.ans);
      const isUserChoice = (letter === userAns);

      if (!optExp) return '';

      return `
        <div class="opt-exp-item ${isAns ? 'is-correct' : (isUserChoice ? 'is-wrong' : '')}">
          <div class="opt-exp-tag ${isAns ? 'opt-exp-correct' : 'opt-exp-wrong'}">
            <span class="opt-exp-icon">${isAns ? '✅' : '❌'}</span>
            <span class="opt-exp-text"><strong>${letter} ${isAns ? '正確理由' : '錯誤原因'}：</strong>${Core.format(optExp)}</span>
          </div>
        </div>
      `;
    }).join('');

    const detailedExplanation = q.detailed_exp || q.exp || '';
    const hasSeparateCitation = (q.exp && q.exp !== q.detailed_exp && !(q.detailed_exp || '').includes(q.exp));

    if (expBodyText) {
      expBodyText.innerHTML = `
        <div class="exp-content">
          ${Core.editorialNote(q)}
          ${q.precision_review ? `<p class="source-note">精確性修訂 ${Core.escape(q.precision_review.reviewed_at)}：${Core.escape(q.precision_review.reason)}<br>${q.precision_review.references.map(url=>Core.escape(url)).join('<br>')}<br>AI 編修，非獨立盲測。</p>` : ''}
          <p class="source-note">${q.task_id ? `考綱 ${Core.escape(q.task_id)} · ` : ''}${Core.escape(q.source_reference || '來源待補')} ${Core.escape(q.source_page ? `頁 ${q.source_page}` : '')} · ${q.shuffle_safe ? '選項順序已隨機化' : '為避免位置引用失真，保留選項順序'}</p>
          ${optExpsHtml ? `
            <div class="options-exp-group">
              <h4 style="margin-bottom:8px; color:var(--text-main); font-size:0.9rem;"><i class="fa-solid fa-list-check"></i> 各選項詳細剖析：</h4>
              ${optExpsHtml}
            </div>
          ` : ''}

          <div class="detailed-exp-section" style="margin-top:16px;">
            <div class="detailed-box-header">
              <i class="fa-solid fa-lightbulb"></i>
              <span>破題關鍵與深入觀念剖析</span>
            </div>
            <div class="detailed-box-body">
              ${Core.format(detailedExplanation)}
              ${q.editorial_review ? `<details><summary>英文解析</summary><p>${Core.escape(q.exp_en)}</p></details>` : ''}
            </div>
            ${hasSeparateCitation ? `
              <div class="detailed-box-ref" style="margin-top:10px;">
                <strong>📚 補充解析：</strong>${Core.format(q.exp)}
              </div>
            ` : ''}
          </div>
        </div>
      `;
    }
  }

  // Quiz Navigation
  if (prevQuestionBtn) {
    prevQuestionBtn.addEventListener('click', () => {
      if (currentIdx > 0) loadQuestion(currentIdx - 1);
    });
  }

  if (nextQuestionBtn) {
    nextQuestionBtn.addEventListener('click', () => {
      advanceQuestion(false);
    });
  }

  if (toggleEnBtn) {
    toggleEnBtn.addEventListener('click', () => {
      isEnVisible = !isEnVisible;
      toggleEnBtn.classList.toggle('active', isEnVisible);
      if (currentQuizList[currentIdx]) loadQuestion(currentIdx);
      if (questionEnPrompt) {
        questionEnPrompt.style.display = isEnVisible ? 'block' : 'none';
      }
    });
  }

  if (bookmarkToggleBtn) {
    bookmarkToggleBtn.addEventListener('click', () => {
      const q = currentQuizList[currentIdx];
      if (!q) return;
      const isBookmarked = Storage.toggleBookmark(q.id);
      bookmarkToggleBtn.classList.toggle('active', isBookmarked);
      bookmarkToggleBtn.innerHTML = `<i class="fa-${isBookmarked ? 'solid' : 'regular'} fa-bookmark"></i> ${isBookmarked ? '已收藏' : '收藏'} <span class="kbd-hint">S</span>`;
    });
  }


  if (copyQuestionBtn) {
    copyQuestionBtn.addEventListener('click', () => {
      const q = currentQuizList[currentIdx];
      if (!q) return;

      const letters = ['A', 'B', 'C', 'D'];
      const keys = ['a', 'b', 'c', 'd'];
      
      const stripHtml = (html) => {
        if (!html) return '';
        return html.replace(/<br\s*[\/]*>/gi, '\n').replace(/<[^>]*>/g, '').trim();
      };

      let source = q.source_bank === 'official-practice-tests-3rd' ? (q.practice_test ? '官方題本・' + q.practice_test : '官方題本') : '鴻鵠題庫';
      if (Core.bankConfig(q.source_bank).editorial) source = q.source_bank === 'reddit-2026' ? 'Reddit 討論啟發・原創題・非官方試題' : '原創情境題・非官方試題';
      if (q.source_bank === 'supplemental-2024-outline' || q.source_bank === 'supplemental-ai-practice') source = '補充題';
      let domainStr = (q.domain || 'Domain 1').replace(/:\s*/, '：');
      
      let qZh = stripHtml(q.q);
      let qEn = stripHtml(q.q_en);
      
      let text = `【CISSP 題目】題號 ${q.id}（${domainStr}・${source}）\n`;
      if (q.image) text += `（本題附原書圖片）\n`;
      
      text += `${qZh}\n`;
      text += keys.map((k, i) => `(${letters[i]}) ${stripHtml(q[k])}`).join('  ') + '\n';
      
      if (qEn) {
        text += `\nEnglish:\n${qEn}\n`;
        text += keys.map((k, i) => {
          let optText = q[`${k}_en`] ? q[`${k}_en`] : q[k];
          return `(${letters[i]}) ${stripHtml(optText)}`;
        }).join('  ') + '\n';
      }

      const isExamOngoing = quizMode !== 'instant' && !quizFinished;
      if (!isExamOngoing && currentAnswers[q.id]) {
        const userAns = currentAnswers[q.id];
        const correctAns = q.ans;
        text += `\n你的答案：${userAns}　正確答案：${correctAns}\n`;
        let expText = q.detailed_exp || q.exp || '';
        text += `解析：${stripHtml(expText).trim()}\n`;
      }

      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => {
          showToast('已複製題目');
        }).catch(err => {
          const ta = document.createElement('textarea');
          ta.value = text;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          document.body.removeChild(ta);
          showToast('已複製題目');
        });
      } else {
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        showToast('已複製題目');
      }
    });
  }

  if (submitExamBtn) {
    submitExamBtn.addEventListener('click', () => {
      requestFinishQuiz();
    });
  }

  if (restartQuizBtn) {
    restartQuizBtn.addEventListener('click', () => {
      switchView('quiz-setup');
    });
  }

  /* ==========================================
     8. GLOBAL KEYBOARD SHORTCUTS
     ========================================== */
  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const activePanel = document.querySelector('.view-panel.active');
    if (!activePanel || activePanel.id !== 'view-quiz-room') return;

    // Ignore when typing in input
    const tag = document.activeElement ? document.activeElement.tagName : '';
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

    const key = e.key;
    const q = currentQuizList[currentIdx];
    if (!q) return;

    // ABCD / 1234 Selection
    const keyMap = {
      'a': 'A', 'A': 'A', '1': 'A',
      'b': 'B', 'B': 'B', '2': 'B',
      'c': 'C', 'C': 'C', '3': 'C',
      'd': 'D', 'D': 'D', '4': 'D'
    };

    if (keyMap[key]) {
      if (window.getSelection().toString().trim() !== '') return;
      e.preventDefault();
      handleOptionSelect(q, keyMap[key]);
      return;
    }

    // Navigation shortcuts
    if (key === 'n' || key === 'N' || key === 'ArrowRight' || key === 'Enter') {
      e.preventDefault();
      advanceQuestion(key === 'Enter');
      return;
    }

    if (key === 'p' || key === 'P' || key === 'ArrowLeft') {
      e.preventDefault();
      if (currentIdx > 0) loadQuestion(currentIdx - 1);
      return;
    }

    // Toggle English
    if (key === 'e' || key === 'E') {
      e.preventDefault();
      if (toggleEnBtn) toggleEnBtn.click();
      return;
    }

    if (key === 'y' || key === 'Y') {
      e.preventDefault();
      if (copyQuestionBtn) copyQuestionBtn.click();
      return;
    }

    // Toggle Bookmark
    if (key === 's' || key === 'S' || key === 'k' || key === 'K') {
      e.preventDefault();
      if (bookmarkToggleBtn) bookmarkToggleBtn.click();
      return;
    }
  });

  /* ==========================================
     9. QUIZ COMPLETION & RESULT SUMMARY
     ========================================== */
  function requestFinishQuiz() {
    if (quizFinished || checkTimeout()) return;
    const { answered, unanswered, total } = Core.scoreSession(currentQuizList, currentAnswers);
    if (unanswered === 0) {
      finishQuiz();
      return;
    }
    const confirmed = confirm(
      `還有 ${unanswered} 題未作答（已答 ${answered} / 共 ${total} 題）。\n未作答的題目不計分、不列入錯題本。\n確定要交卷嗎？`
    );
    if (!checkTimeout() && confirmed) {
      finishQuiz();
    }
  }

  function applyExamReviewFilter(filter) {
    const reviewList = document.getElementById('examReviewList');
    if (examReviewFilterGroup) {
      examReviewFilterGroup.querySelectorAll('.review-seg-btn').forEach(btn => {
        const active = btn.getAttribute('data-review-filter') === filter;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-selected', String(active));
      });
    }

    let visibleCount = 0;
    if (reviewList) {
      reviewList.querySelectorAll('.mistake-card[data-status]').forEach(card => {
        const st = card.getAttribute('data-status');
        const show = filter === 'all' || st === filter;
        card.style.display = show ? '' : 'none';
        if (show) visibleCount++;
      });
    }

    if (examReviewEmpty) {
      if (visibleCount === 0) {
        if (filter === 'wrong') examReviewEmpty.textContent = '🎉 這次沒有答錯的題目';
        else if (filter === 'unanswered') examReviewEmpty.textContent = '✅ 這次每題都有作答';
        else examReviewEmpty.textContent = '本次測驗沒有題目';
        examReviewEmpty.style.display = 'block';
      } else {
        examReviewEmpty.style.display = 'none';
      }
    }
  }

  function finishQuiz() {
    if (quizFinished) return;
    const endedAt = Date.now();
    pauseQuestionTime();
    secondsElapsed = Math.max(0, Math.floor((endedAt - startedAt) / 1000));
    if (timeLimitSec && secondsElapsed >= timeLimitSec) {
      timedOut = true;
      secondsElapsed = timeLimitSec;
    }
    quizFinished = true;
    if (quizTimer) clearInterval(quizTimer);

    const validLetters = ['A', 'B', 'C', 'D'];
    const summary = Core.scoreSession(currentQuizList, currentAnswers);

    if (quizMode !== 'instant') {
      currentQuizList.forEach(q => {
        const userAns = currentAnswers[q.id];
        if (!validLetters.includes(userAns)) return;
        const isCorrect = (userAns === q.ans);
        markCompleted(q);
        Storage.recordAnswer(q.domain || 'Domain 1', isCorrect);
        if (!isCorrect) Storage.addMistake(q.id);
      });
    }

    if (summary.answered) {
      const record = Core.sessionRecord({mode: quizMode, list: currentQuizList, answers: currentAnswers,
        timesMs, durationSec: secondsElapsed, timeLimitSec, timedOut, endedAt});
      try {
        localStorage.setItem(Storage.KEY_SESSIONS, JSON.stringify(Core.addSessionToHistory(Storage.getSessions(), record)));
      } catch { showToast('無法儲存本次測驗紀錄，請檢查瀏覽器儲存空間。'); }
    }
    const sim = quizMode === 'sim';
    document.getElementById('simResult').hidden = !sim;
    document.getElementById('resultDetails').hidden = sim;
    if (sim) {
      document.getElementById('showSimDetails').hidden = false;
      document.getElementById('simTendency').textContent = Core.passTendency(summary).label;
      document.getElementById('simSummary').textContent =
        `答對率 ${summary.pct}%｜已作答 ${summary.answered} / ${summary.total} 題｜用時 ${formatTime(secondsElapsed)}${timedOut ? '（時間到自動交卷）' : ''}`;
    }
    renderTimeInsights();
    if (resultScoreVal) {
      resultScoreVal.textContent = summary.answered === 0 ? '—' : sim ? `練習答對率 ${summary.pct}%` : `${summary.pct} 分`;
    }
    if (resultSubText) {
      const stats = Storage.getStats();
      const todayPct = stats.todayAnswered > 0 ? Math.round((stats.todayCorrect / stats.todayAnswered) * 100) : 0;
      const firstLine = summary.answered === 0
        ? '本次沒有作答任何題目'
        : `答對 <strong>${summary.correct}</strong> 題 / 已作答 <strong>${summary.answered}</strong> 題（答對率 ${summary.pct}%）`;
      const secondLine = summary.unanswered === 0
        ? `本卷共 <strong>${summary.total}</strong> 題，全部作答`
        : `本卷共 <strong>${summary.total}</strong> 題，未作答 <strong>${summary.unanswered}</strong> 題（不計分、不列入錯題本）`;
      resultSubText.innerHTML = `
        ${firstLine}<br>
        ${secondLine}<br>
        <span>此為練習答對率，不是 ISC2 正式考試的量尺分數或通過機率。</span><br>
        <span style="display:inline-block; margin-top:6px; color:#34d399; font-weight:600;">
          🌟 今日累積答對率：${todayPct}% (今日共答對 ${stats.todayCorrect}/${stats.todayAnswered} 題)
        </span>
      `;
    }

    if (resultDomainBreakdown) {
      const domainLabels = {};
      currentQuizList.forEach(q => {
        const dk = Core.domainKey(q.domain || 'Domain 1');
        if (!domainLabels[dk]) domainLabels[dk] = q.domain || `Domain ${dk}`;
      });
      resultDomainBreakdown.innerHTML = Object.entries(summary.byDomain).map(([dk, stat]) => {
        const label = domainLabels[dk] || `Domain ${dk}`;
        const scoreText = stat.answered > 0
          ? `${stat.correct}/${stat.answered} (${Math.round((stat.correct / stat.answered) * 100)}%)`
          : '未作答';
        return `
          <div class="result-breakdown-item">
            <span><strong>${Core.escape(label)}</strong></span>
            <span>${scoreText}</span>
          </div>
        `;
      }).join('');
    }

    if (reviewExamQuestionsBtn) {
      reviewExamQuestionsBtn.innerHTML = summary.wrong > 0
        ? `<i class="fa-solid fa-list-check"></i> 檢視錯題與解析 (${summary.wrong})`
        : `<i class="fa-solid fa-list-check"></i> 逐題檢視解析`;
    }

    const allById = new Map(allQuestions.map(q => [q.id, q]));
    const currentById = new Map(currentQuizList.map(q => [q.id, q]));
    lastSessionWrongQuestions = summary.wrongIds
      .map(id => allById.get(id) || currentById.get(id))
      .filter(Boolean);

    if (retrySessionWrongBtn) {
      retrySessionWrongBtn.style.display = summary.wrong > 0 ? 'inline-flex' : 'none';
    }

    if (examReviewFilterGroup) {
      const wrongBtn = examReviewFilterGroup.querySelector('[data-review-filter="wrong"]');
      const unansweredBtn = examReviewFilterGroup.querySelector('[data-review-filter="unanswered"]');
      const allBtn = examReviewFilterGroup.querySelector('[data-review-filter="all"]');
      if (wrongBtn) wrongBtn.textContent = `錯題 (${summary.wrong})`;
      if (unansweredBtn) unansweredBtn.textContent = `未作答 (${summary.unanswered})`;
      if (allBtn) allBtn.textContent = `全部 (${summary.total})`;
    }

    // Build Exam Review List
    const reviewList = document.getElementById('examReviewList');
    if (reviewList) {
      reviewList.innerHTML = currentQuizList.map(q => {
        const userAns = currentAnswers[q.id];
        const status = !validLetters.includes(userAns)
          ? 'unanswered'
          : (userAns === q.ans ? 'correct' : 'wrong');
        return createQuestionReviewCardHtml(q, {
          userAns: validLetters.includes(userAns) ? userAns : null,
          showBookmarkBtn: true,
          status
        });
      }).join('');
      bindCardActions(reviewList);
    }

    applyExamReviewFilter(summary.wrong > 0 ? 'wrong' : 'all');

    const reviewContainer = document.getElementById('examReviewContainer');
    if (reviewContainer) reviewContainer.style.display = 'none';

    switchView('quiz-result');
  }

  function renderTimeInsights() {
    const {avgSec, slowIds, rushedWrongIds} = Core.timeInsights(currentQuizList, currentAnswers, timesMs);
    const links = (title, ids, showSeconds) => ids.length ? `<div><strong>${title}</strong>
      ${ids.map(id => `<button type="button" class="time-link" data-id="${id}">#${id}${showSeconds ? `（${Math.round(timesMs[id] / 1000)} 秒）` : ''}</button>`).join(' ')}
      </div>` : '';
    document.getElementById('timeInsights').innerHTML = `<h3>作答時間</h3><p>平均每題 ${avgSec} 秒</p>
      ${links('耗時題目', slowIds.slice(0, 5), true)}${links('秒答但答錯', rushedWrongIds, false)}`;
  }

  document.getElementById('timeInsights').addEventListener('click', event => {
    const button = event.target.closest('button[data-id]');
    if (!button) return;
    document.getElementById('examReviewContainer').style.display = 'block';
    applyExamReviewFilter('all');
    document.querySelector(`#examReviewList [data-id="${button.dataset.id}"]`)?.scrollIntoView({block: 'start'});
  });

  document.getElementById('showSimDetails').addEventListener('click', event => {
    document.getElementById('resultDetails').hidden = false;
    document.getElementById('examReviewContainer').style.display = 'block';
    event.currentTarget.hidden = true;
    document.getElementById('resultDetails').scrollIntoView({block: 'start'});
  });

  if (reviewExamQuestionsBtn) {
    reviewExamQuestionsBtn.addEventListener('click', () => {
      const reviewContainer = document.getElementById('examReviewContainer');
      if (reviewContainer) {
        reviewContainer.style.display = reviewContainer.style.display === 'none' ? 'block' : 'none';
      }
    });
  }

  if (examReviewFilterGroup) {
    examReviewFilterGroup.querySelectorAll('.review-seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        applyExamReviewFilter(btn.getAttribute('data-review-filter'));
      });
    });
  }

  if (retrySessionWrongBtn) {
    retrySessionWrongBtn.addEventListener('click', () => {
      if (!lastSessionWrongQuestions.length) return;
      startQuizCustomList(lastSessionWrongQuestions, 'instant', '本次錯題重刷');
    });
  }

  /* Helper to create card HTML */
  function createQuestionReviewCardHtml(q, options = {}) {
    if (!q.option_ids) q = Core.prepareQuestion({ ...q, shuffle_safe: false });
    const { userAns = null, isMistakeView = false, showBookmarkBtn = true, status = null } = options;
    const isBookmarked = Storage.getBookmarks().includes(q.id);
    const todayMistakes = Storage.getTodayMistakes();
    const isTodayMistake = todayMistakes.includes(q.id);

    const letters = ['A', 'B', 'C', 'D'];
    const keys = ['a', 'b', 'c', 'd'];

    const correctLetter = q.ans;
    const correctKey = correctLetter.toLowerCase();
    const correctText = q[correctKey] || '';

    const optionsHtml = keys.map((k, i) => {
      const letter = letters[i];
      const optText = q[k] || '';
      const isCorrect = (letter === correctLetter);
      const isSelectedWrong = (userAns && userAns === letter && !isCorrect);
      const optExp = q[`opt_${k}_exp`];

      let itemClass = '';
      if (isCorrect) itemClass = 'opt-is-correct';
      else if (isSelectedWrong) itemClass = 'opt-is-wrong';

      return `
        <div class="mistake-option-item ${itemClass}">
          <div class="opt-main-row">
            <span class="opt-badge">${letter}</span>
            <span class="opt-label-text">${sanitizeHtml(optText)}</span>
            ${isCorrect ? '<span class="opt-correct-chip"><i class="fa-solid fa-circle-check"></i> 正確答案</span>' : ''}
            ${isSelectedWrong ? '<span class="opt-wrong-chip"><i class="fa-solid fa-circle-xmark"></i> 你的選擇</span>' : ''}
          </div>
          ${optExp ? `
            <div class="opt-exp-tag ${isCorrect ? 'opt-exp-correct' : 'opt-exp-wrong'}">
              <span class="opt-exp-icon">${isCorrect ? '✅' : '❌'}</span>
              <span class="opt-exp-text"><strong>${letter} ${isCorrect ? '正確理由' : '錯誤原因'}：</strong>${Core.format(optExp)}</span>
            </div>
          ` : ''}
        </div>
      `;
    }).join('');

    const detailedExplanation = q.detailed_exp || q.exp || '';
    const hasSeparateCitation = (q.exp && q.exp !== q.detailed_exp && !(q.detailed_exp || '').includes(q.exp));

    return `
      <div class="mistake-card card" id="card-q-${q.id}" data-id="${q.id}"${status ? ` data-status="${status}"` : ''}>
        <div class="mistake-header">
          <div class="mistake-meta">
            <span class="q-badge">#${q.id}</span>
            <span class="domain-pill">${sanitizeHtml(q.domain)}</span>
            <span class="quality-pill ${q.content_status === 'approved' ? '' : 'is-provisional'}">${Core.escape(qualityTagFor(q))}</span>
            ${isMistakeView && isTodayMistake ? `<span class="today-chip"><i class="fa-solid fa-bolt"></i> 今日新增</span>` : ''}
          </div>
          <div class="mistake-actions">
            ${status ? `<span class="question-time">用時 ${Math.round((timesMs[q.id] || 0) / 1000)}s</span>` : ''}
            ${q.q_en ? `
              <button class="icon-btn btn-toggle-en-card" data-id="${q.id}">
                <i class="fa-solid fa-language"></i> 英文題幹
              </button>
            ` : ''}
            ${showBookmarkBtn ? `
              <button class="icon-btn btn-card-bookmark ${isBookmarked ? 'active' : ''}" data-id="${q.id}">
                <i class="fa-${isBookmarked ? 'solid' : 'regular'} fa-bookmark"></i> <span>${isBookmarked ? '已收藏' : '收藏'}</span>
              </button>
            ` : ''}
            ${isMistakeView ? `
              <button class="icon-btn btn-remove-mistake text-danger" data-id="${q.id}" title="已熟練掌握，移出錯題本">
                <i class="fa-solid fa-circle-check"></i> 移出錯題本
              </button>
            ` : ''}
          </div>
        </div>

        <div class="mistake-prompt">
          ${Core.editorialNote(q)}
          <p class="source-note">${Core.escape(q.reviewer_type === 'agent_editorial' ? 'AI 編修，尚非獨立驗證' : '歷史題目，語意待查證')} · ${q.task_id ? `考綱 ${Core.escape(q.task_id)} · ` : ''}${Core.escape(q.source_reference || '來源待補')} ${Core.escape(q.source_page ? `頁 ${q.source_page}` : '')}</p>
          <div class="prompt-zh">${q.id}. ${sanitizeHtml(q.q)}</div>
          ${q.q_en ? `<div class="prompt-en" id="en-prompt-card-${q.id}" style="display:none;">${sanitizeHtml(q.q_en)}</div>` : ''}
        </div>

        <div class="mistake-options-list">
          ${optionsHtml}
        </div>

        <div class="mistake-detailed-box">
          <div class="detailed-box-header">
            <i class="fa-solid fa-lightbulb"></i>
            <span>破題關鍵與深入觀念剖析</span>
          </div>
          <div class="detailed-box-answer">
            <span class="ans-label">正確答案：</span>
            <span class="ans-badge">${correctLetter}</span>
            <span class="ans-text">${sanitizeHtml(correctText)}</span>
          </div>
          <div class="detailed-box-body">
            ${Core.format(detailedExplanation)}
          </div>
          ${hasSeparateCitation ? `
            <div class="detailed-box-ref">
              <strong>📚 補充解析：</strong>${Core.format(q.exp)}
            </div>
          ` : ''}
        </div>
      </div>
    `;
  }

  function bindCardActions(container) {
    if (!container) return;

    // Toggle English prompt
    container.querySelectorAll('.btn-toggle-en-card').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-id');
        const enEl = document.getElementById(`en-prompt-card-${id}`);
        if (enEl) {
          const isShown = (enEl.style.display === 'block');
          enEl.style.display = isShown ? 'none' : 'block';
          btn.classList.toggle('active', !isShown);
        }
      });
    });



    // Toggle Bookmark
    container.querySelectorAll('.btn-card-bookmark').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.getAttribute('data-id'), 10);
        const isBookmarked = Storage.toggleBookmark(id);
        btn.classList.toggle('active', isBookmarked);
        btn.innerHTML = `<i class="fa-${isBookmarked ? 'solid' : 'regular'} fa-bookmark"></i> <span>${isBookmarked ? '已收藏' : '收藏'}</span>`;
      });
    });

    // Remove from Mistakes
    container.querySelectorAll('.btn-remove-mistake').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.getAttribute('data-id'), 10);
        Storage.removeMistake(id);
        showToast('✨ 已將該題移出錯題本！繼續保持！');

        const card = document.getElementById(`card-q-${id}`);
        if (card) {
          card.style.transition = 'all 0.3s ease';
          card.style.opacity = '0';
          card.style.transform = 'translateY(-10px)';
          setTimeout(() => {
            card.remove();
            const listEl = document.getElementById('mistakesList');
            if (listEl && listEl.children.length === 0) {
              listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🎉 太厲害了！目前沒有任何錯題紀錄。</div>`;
            }
          }, 300);
        }
      });
    });
  }

  /* ==========================================
     10. MISTAKES & BOOKMARKS VIEWS
     ========================================== */
  function renderMistakesView() {
    const listEl = document.getElementById('mistakesList');
    if (!listEl) return;

    const domainFilter = document.getElementById('mistakesDomainFilter');
    const searchInput = document.getElementById('mistakesSearchInput');

    const selectedDomain = domainFilter ? domainFilter.value : 'ALL';
    const query = searchInput ? searchInput.value.trim().toLowerCase() : '';

    const allMistakeIds = Storage.getMistakes();
    const todayMistakeIds = Storage.getTodayMistakes();

    const targetIds = (currentMistakesTimeFilter === 'today') ? todayMistakeIds : allMistakeIds;
    let items = allQuestions.filter(q => targetIds.includes(q.id));

    if (selectedDomain !== 'ALL') {
      items = items.filter(q => q.domain && q.domain.includes(selectedDomain));
    }

    if (query) {
      items = items.filter(q =>
        String(q.id).includes(query) ||
        (q.q && q.q.toLowerCase().includes(query)) ||
        (q.q_en && q.q_en.toLowerCase().includes(query)) ||
        (q.detailed_exp && q.detailed_exp.toLowerCase().includes(query))
      );
    }

    updateBadges();

    if (items.length === 0) {
      if (targetIds.length === 0) {
        if (currentMistakesTimeFilter === 'today') {
          listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🎉 今日尚未產生任何錯題！太棒了！</div>`;
        } else {
          listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🎉 太厲害了！目前沒有任何錯題紀錄。</div>`;
        }
      } else {
        listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🔍 找不到符合篩選條件的錯題。</div>`;
      }
      return;
    }

    listEl.innerHTML = items.map(q => createQuestionReviewCardHtml(q, {
      isMistakeView: true,
      showBookmarkBtn: true
    })).join('');

    bindCardActions(listEl);
  }

  // Mistakes Time Filter Tabs
  if (tabAllMistakes) {
    tabAllMistakes.addEventListener('click', () => {
      currentMistakesTimeFilter = 'all';
      tabAllMistakes.classList.add('active');
      if (tabTodayMistakes) tabTodayMistakes.classList.remove('active');
      renderMistakesView();
    });
  }

  if (tabTodayMistakes) {
    tabTodayMistakes.addEventListener('click', () => {
      currentMistakesTimeFilter = 'today';
      tabTodayMistakes.classList.add('active');
      if (tabAllMistakes) tabAllMistakes.classList.remove('active');
      renderMistakesView();
    });
  }

  // Bind filter events for mistakes view
  const mistakesDomainFilter = document.getElementById('mistakesDomainFilter');
  if (mistakesDomainFilter) {
    mistakesDomainFilter.addEventListener('change', renderMistakesView);
  }
  const mistakesSearchInput = document.getElementById('mistakesSearchInput');
  if (mistakesSearchInput) {
    mistakesSearchInput.addEventListener('input', renderMistakesView);
  }

  function renderBookmarksView() {
    const listEl = document.getElementById('bookmarksList');
    if (!listEl) return;

    const domainFilter = document.getElementById('bookmarksDomainFilter');
    const searchInput = document.getElementById('bookmarksSearchInput');

    const selectedDomain = domainFilter ? domainFilter.value : 'ALL';
    const query = searchInput ? searchInput.value.trim().toLowerCase() : '';

    const bookmarks = Storage.getBookmarks();
    let items = allQuestions.filter(q => bookmarks.includes(q.id));

    if (selectedDomain !== 'ALL') {
      items = items.filter(q => q.domain && q.domain.includes(selectedDomain));
    }

    if (query) {
      items = items.filter(q =>
        String(q.id).includes(query) ||
        (q.q && q.q.toLowerCase().includes(query)) ||
        (q.q_en && q.q_en.toLowerCase().includes(query)) ||
        (q.detailed_exp && q.detailed_exp.toLowerCase().includes(query))
      );
    }

    if (items.length === 0) {
      if (bookmarks.length === 0) {
        listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">尚未收藏任何題目喔。</div>`;
      } else {
        listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🔍 找不到符合篩選條件的收藏題目。</div>`;
      }
      return;
    }

    listEl.innerHTML = items.map(q => createQuestionReviewCardHtml(q, {
      isMistakeView: false,
      showBookmarkBtn: true
    })).join('');

    bindCardActions(listEl);
  }

  // Bind filter events for bookmarks view
  const bookmarksDomainFilter = document.getElementById('bookmarksDomainFilter');
  if (bookmarksDomainFilter) {
    bookmarksDomainFilter.addEventListener('change', renderBookmarksView);
  }
  const bookmarksSearchInput = document.getElementById('bookmarksSearchInput');
  if (bookmarksSearchInput) {
    bookmarksSearchInput.addEventListener('input', renderBookmarksView);
  }

  const modeLabels = {instant: '即時', exam: '考試', sim: '仿真'};

  function renderSessionTrend(history) {
    const rows = history.slice(0, 20).map(row => ({
      date: new Date(row.endedAt).toLocaleDateString('zh-TW'),
      mode: typeof row.mode === 'string' && Object.hasOwn(modeLabels, row.mode) ? row.mode : 'unknown',
      correct: row.correct, answered: row.answered,
      pct: row.answered ? Math.round(100 * row.correct / row.answered) : 0,
      duration: Number.isSafeInteger(row.durationSec) && row.durationSec >= 0 ? formatTime(row.durationSec) : '—'
    }));
    let chart = '<p>完成至少 2 場測驗後會顯示趨勢</p>';
    if (rows.length >= 2) {
      const points = rows.slice().reverse().map((row, i) => ({...row,
        x: 44 + 440 * i / (rows.length - 1), y: 132 - 1.2 * row.pct}));
      chart = `<svg class="trend-chart" width="100%" viewBox="0 0 500 164" role="img" aria-label="最近測驗答對率，由舊到新">
        <path class="trend-axis" d="M44 12 V132 H484"/>
        <text x="0" y="17">100%</text><text x="12" y="132">0%</text>
        <path class="trend-reference" d="M44 48 H484"/><text x="48" y="43">參考 70%</text>
        <text x="44" y="155">第 1 場</text><text x="484" y="155" text-anchor="end">第 ${rows.length} 場</text>
        <polyline points="${points.map(p => `${p.x},${p.y}`).join(' ')}"/>
        ${points.map(p => `<circle class="trend-${p.mode}" cx="${p.x}" cy="${p.y}" r="5">
          <title>${p.date} · ${modeLabels[p.mode] || '—'} · 答對率 ${p.pct}%</title></circle>`).join('')}
        </svg><div class="trend-legend">${Object.entries(modeLabels).map(([mode, label]) =>
          `<span><i class="trend-${mode}"></i>${label}</span>`).join('')}</div>`;
    }
    const table = rows.length ? `<table class="session-table"><caption>最近 ${Math.min(rows.length, 5)} 場</caption>
      <thead><tr><th>日期</th><th>模式</th><th>答對／已作答</th><th>答對率</th><th>用時</th></tr></thead>
      <tbody>${rows.slice(0, 5).map(r => `<tr><td>${r.date}</td><td>${modeLabels[r.mode] || '—'}</td>
        <td>${r.correct}/${r.answered}</td><td>${r.pct}%</td><td>${r.duration}</td></tr>`).join('')}</tbody></table>` : '';
    document.getElementById('sessionTrend').innerHTML = chart + table;
  }

  function renderWeakDomains(stats, domains) {
    const rows = Core.weakDomains(stats, domainWeights);
    const highest = rows[0].priority || 1;
    document.getElementById('weakDomains').innerHTML = rows.map((row, i) => {
      const {domainKey, weight, accuracy, answered, insufficient, priority} = row;
      return `<div class="weak-domain"><strong>${domains[Number(domainKey) - 1]}</strong>
        <p>權重 ${weight}% · 答對率 ${answered ? Math.round(accuracy * 100) + '%' : '—'} · 樣本 ${answered} 題</p>
        <div class="priority-track"><span style="width:${100 * priority / highest}%"></span></div>
        ${insufficient ? '<small>樣本不足（&lt;10 題）</small>' : i < 3 ?
          `<button type="button" class="btn btn-outline" data-domain="Domain ${domainKey}">針對此領域練 25 題</button>` : ''}
      </div>`;
    }).join('');
  }

  document.getElementById('weakDomains').addEventListener('click', event => {
    const button = event.target.closest('button[data-domain]');
    if (button) startQuiz(button.dataset.domain, 25, 'instant');
  });

  function renderAnalyticsView() {
    const grid = document.getElementById('domainsAnalyticsGrid');
    if (!grid) return;

    const stats = Storage.getStats();
    let modeSummary = document.getElementById('modeStatsSummary');
    if (!modeSummary) {
      modeSummary = document.createElement('p');
      modeSummary.id = 'modeStatsSummary';
      modeSummary.className = 'source-note';
      grid.before(modeSummary);
    }
    modeSummary.textContent = `新版分模式紀錄：即時練習 ${stats.modes.instant.correct}/${stats.modes.instant.answered}；考試交卷 ${stats.modes.exam.correct}/${stats.modes.exam.answered}；仿真模考 ${stats.modes.sim.correct}/${stats.modes.sim.answered}（答對／計分題數）。歷史紀錄無模式資訊，不強行回填。`;
    const domains = [
      'Domain 1: 安全與風險管理',
      'Domain 2: 資產安全',
      'Domain 3: 安全架構與工程',
      'Domain 4: 通訊與網路安全',
      'Domain 5: 身分識別與存取管理 (IAM)',
      'Domain 6: 安全評估與測試',
      'Domain 7: 安全營運',
      'Domain 8: 軟體開發安全'
    ];

    renderSessionTrend(Storage.getSessions());
    renderWeakDomains(stats.domainStats, domains);
    grid.innerHTML = domains.map(d => {
      const dStat = stats.domainStats[Core.domainKey(d)] || { answered: 0, correct: 0 };
      const pct = dStat.answered > 0 ? Math.round((dStat.correct / dStat.answered) * 100) : 0;

      return `
        <div style="background:var(--bg-main); border:1px solid var(--border-color); padding:16px; border-radius:12px; margin-bottom:12px;">
          <div style="display:flex; justify-content:space-between; font-size:0.9rem; margin-bottom:6px;">
            <span><strong>${d}</strong></span>
            <span>答對率：<strong style="color:${pct >= 70 ? 'var(--color-success)' : 'var(--color-danger)'}">${pct}%</strong> (${dStat.correct}/${dStat.answered})</span>
          </div>
          <div style="height:8px; background:var(--bg-elevated); border-radius:99px; overflow:hidden;">
            <div style="height:100%; width:${pct}%; background:${pct >= 70 ? 'var(--color-success)' : 'var(--color-gold)'}; border-radius:99px;"></div>
          </div>
        </div>
      `;
    }).join('');
  }

  // Reset Stats Button
  if (resetStatsBtn) {
    resetStatsBtn.addEventListener('click', () => {
      if (confirm('確定要重設所有統計數據嗎？\n這將重設歷史累積正確率與領域戰績，讓您擁有乾淨的新起點。\n（您的錯題本與收藏庫將會保留）')) {
        Storage.resetStats();
        renderAnalyticsView();
        showToast('✨ 已重設歷史答題統計，開始全新的練習紀錄！');
      }
    });
  }

  /* ==========================================
     11. BACKUP & RESTORE DATA
     ========================================== */
  if (backupBtn) {
    backupBtn.addEventListener('click', () => backupModal.classList.add('active'));
  }
  if (closeBackupModalBtn) {
    closeBackupModalBtn.addEventListener('click', () => backupModal.classList.remove('active'));
  }

  if (exportProgressBtn) {
    exportProgressBtn.addEventListener('click', () => {
      const data = {
        version: 2,
        bankId: currentBank,
        bankVersion: bankManifest.version,
        mistakes: savedIds(Storage.KEY_MISTAKES),
        mistakeRecords: Storage.getMistakeRecords(),
        bookmarks: savedIds(Storage.KEY_BOOKMARKS),
        stats: Storage.getStats(),
        coverage: readCoverage(),
        sessions: Storage.getSessions()
      };

      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cissp_${currentBank}_backup_${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast('🎉 成功匯出學習進度 JSON 備份檔！');
    });
  }

  if (importFileInput) {
    importFileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      if (file.size > 5 * 1024 * 1024) { showToast('備份檔不可超過 5 MB。'); return; }

      const reader = new FileReader();
      reader.onload = (event) => {
        try {
          if (!bankReady) throw Error('Wait for question bank');
          const raw = JSON.parse(event.target.result);
          Core.assertBackupBank(raw, currentBank);
          const data = Core.migrateProgress(Core.parseBackup(raw), bankManifest.aliases, allQuestions.map(q => q.id));
          const entries = [[Storage.KEY_MISTAKES, data.mistakes], [Storage.KEY_MISTAKE_RECORDS, data.mistakeRecords], [Storage.KEY_BOOKMARKS, data.bookmarks], [Storage.KEY_STATS, data.stats]];
          entries.push([Storage.KEY_BANK_VERSION, bankManifest.version]);
          if (data.coverage !== undefined) entries.push([Storage.KEY_COVERAGE, data.coverage]);
          if (data.sessions !== undefined) entries.push([Storage.KEY_SESSIONS, data.sessions.slice(0, 50)]);
          Core.writeStorage(localStorage, entries);

          updateBadges();
          renderStatsOverview();
          if (document.getElementById('view-analytics').classList.contains('active')) renderAnalyticsView();
          backupModal.classList.remove('active');
          showToast('✨ 成功匯入學習進度！');
        } catch (err) {
          showToast('無法匯入：請確認備份格式與目前題庫相同；原創題庫不接受未標示題庫的舊備份。');
        }
      };
      reader.readAsText(file);
    });
  }

  /* ==========================================
     12. SANITIZE & TOAST
     ========================================== */
  function sameText(a, b) {
    const norm = s => String(s || '').trim().replace(/\s+/g, ' ').toLowerCase();
    return norm(a) === norm(b);
  }

  function sanitizeHtml(str) {
    if (typeof str !== 'string') return '';
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function showToast(msg) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<i class="fa-solid fa-shield-halved"></i> <span>${msg}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  window.showToast = showToast;
});
