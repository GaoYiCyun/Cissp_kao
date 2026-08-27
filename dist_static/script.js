/**
 * CISSP Practice Hub - Static Single-Page Application (SPA) Engine
 * LocalStorage Persistence, Quiz Engine & Interactive ABCD Option Bars
 */

document.addEventListener('DOMContentLoaded', () => {

  /* ==========================================
     1. LOCALSTORAGE PERSISTENCE ENGINE
     ========================================== */
  const Storage = {
    KEY_MISTAKES: 'cissp_mistakes',
    KEY_MISTAKE_RECORDS: 'cissp_mistake_records',
    KEY_BOOKMARKS: 'cissp_bookmarks',
    KEY_STATS: 'cissp_stats',

    getTodayDateStr() {
      const d = new Date();
      const year = d.getFullYear();
      const month = String(d.getMonth() + 1).padStart(2, '0');
      const day = String(d.getDate()).padStart(2, '0');
      return `${year}-${month}-${day}`;
    },

    getMistakes() {
      return JSON.parse(localStorage.getItem(this.KEY_MISTAKES)) || [];
    },
    getMistakeRecords() {
      return JSON.parse(localStorage.getItem(this.KEY_MISTAKE_RECORDS)) || [];
    },
    saveMistakes(list, records = null) {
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
      return JSON.parse(localStorage.getItem(this.KEY_BOOKMARKS)) || [];
    },
    saveBookmarks(list) {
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
        streak: 1,
        lastDate: today,
        domainStats: {},
        dailyHistory: {}
      };
      const saved = JSON.parse(localStorage.getItem(this.KEY_STATS));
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
        streak: 1,
        lastDate: today,
        domainStats: {},
        dailyHistory: {}
      };
      this.saveStats(resetData);
    },
    recordAnswer(domain, isCorrect) {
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
        stats.streak = (stats.streak || 0) + 1;
        stats.lastDate = today;
      }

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
  let quizMode = 'instant'; // 'instant' or 'exam'
  let quizTimer = null;
  let secondsElapsed = 0;
  let isEnVisible = false;
  let currentMistakesTimeFilter = 'all'; // 'all' or 'today'

  /* ==========================================
     3. DOM ELEMENTS
     ========================================== */
  const viewPanels = document.querySelectorAll('.view-panel');
  const navBtns = document.querySelectorAll('.nav-btn[data-view]');
  const mistakeBadge = document.getElementById('mistakeBadge');
  const bookmarkBadge = document.getElementById('bookmarkBadge');

  const setupDomain = document.getElementById('setupDomain');
  const setupQuality = document.getElementById('setupQuality');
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
  fetch('questions.json')
    .then(res => res.json())
    .then(data => {
      allQuestions = data.map(question => ({
        ...question,
        content_status: question.content_status || 'provisional',
        quality_flags: Array.isArray(question.quality_flags) ? question.quality_flags : []
      }));
      const approvedCount = allQuestions.filter(question => question.content_status === 'approved').length;
      if (questionBankCount) questionBankCount.textContent = allQuestions.length.toLocaleString('zh-TW');
      if (qualityPoolSummary) {
        qualityPoolSummary.textContent = `QA 通過 ${approvedCount.toLocaleString('zh-TW')} 題；完整練習 ${allQuestions.length.toLocaleString('zh-TW')} 題。可疑、來源矛盾及重複題已在發布前排除。`;
      }
      updateBadges();
      renderStatsOverview();
      showToast(`✨ 成功載入 ${allQuestions.length} 題 CISSP 精選題庫！`);
    })
    .catch(err => {
      console.error('Failed to load questions.json', err);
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

    if (statStreak) statStreak.textContent = `${stats.streak || 1} 天`;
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
      switchView(viewId);
    });
  });

  /* ==========================================
     6. QUIZ SETUP & ENGINE
     ========================================== */
  let selectedCount = 10;
  answerModeCards.forEach(card => {
    const input = card.querySelector('input[name="answerMode"]');
    if (!input) return;
    input.addEventListener('change', () => {
      answerModeCards.forEach(item => item.classList.remove('active'));
      card.classList.add('active');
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
      quizMode = document.querySelector('input[name="answerMode"]:checked').value;
      startQuiz(domainVal, selectedCount, quizMode);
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

  function startQuiz(domainFilter, count, mode) {
    let pool = allQuestions;
    const qualityFilter = setupQuality ? setupQuality.value : 'approved';
    if (qualityFilter === 'approved') {
      pool = pool.filter(q => q.content_status === 'approved');
    }
    if (domainFilter !== 'ALL') {
      pool = pool.filter(q => q.domain && q.domain.includes(domainFilter));
    }

    if (pool.length === 0) {
      showToast('⚠️ 該領域目前無對應題目');
      return;
    }

    const selectedList = mode === 'exam' && domainFilter === 'ALL'
      ? selectWeightedExamQuestions(pool, count)
      : fisherYatesShuffle(pool).slice(0, count);

    if (selectedList.length < count) {
      showToast(`此條件目前只有 ${selectedList.length} 題，已全部加入測驗。`);
    }
    startQuizCustomList(selectedList, mode, domainFilter === 'ALL' ? '全領域測驗' : domainFilter);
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
    const domainWeights = {
      'Domain 1': 16,
      'Domain 2': 10,
      'Domain 3': 13,
      'Domain 4': 13,
      'Domain 5': 13,
      'Domain 6': 12,
      'Domain 7': 13,
      'Domain 8': 10
    };
    const targetCount = Math.min(count, pool.length);
    const allocations = Object.entries(domainWeights).map(([domain, weight]) => {
      const exact = (targetCount * weight) / 100;
      return { domain, count: Math.floor(exact), remainder: exact % 1 };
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
    const letters = ['A', 'B', 'C', 'D'];
    const keys = ['a', 'b', 'c', 'd'];
    const options = keys.map((key, index) => ({
      text: question[key] || '',
      explanation: question[`opt_${key}_exp`] || '',
      isCorrect: question.ans === letters[index]
    }));
    const shuffledOptions = fisherYatesShuffle(options);
    const randomized = { ...question };
    shuffledOptions.forEach((option, index) => {
      const key = keys[index];
      randomized[key] = option.text;
      randomized[`opt_${key}_exp`] = option.explanation;
      if (option.isCorrect) randomized.ans = letters[index];
    });
    return randomized;
  }

  function startQuizCustomList(list, mode, titleLabel) {
    currentQuizList = list.map(randomizeQuestionOptions);
    currentIdx = 0;
    currentAnswers = {};
    quizMode = mode;
    secondsElapsed = 0;
    isEnVisible = false;

    if (quizTimer) clearInterval(quizTimer);
    quizTimer = setInterval(() => {
      secondsElapsed++;
      const mins = String(Math.floor(secondsElapsed / 60)).padStart(2, '0');
      const secs = String(secondsElapsed % 60).padStart(2, '0');
      if (quizTimerText) quizTimerText.textContent = `${mins}:${secs}`;
    }, 1000);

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
    if (dockPrevBtn) dockPrevBtn.disabled = (currentIdx === 0);
    const isLast = (currentIdx === total - 1);
    if (dockNextText) dockNextText.textContent = isLast ? '提交試卷' : '下一題';
  }

  function loadQuestion(idx) {
    if (idx < 0 || idx >= currentQuizList.length) return;
    currentIdx = idx;
    const q = currentQuizList[currentIdx];
    if (!q) return;

    // Progress updates
    if (currentQuestionNum) currentQuestionNum.textContent = idx + 1;
    if (totalQuestionsNum) totalQuestionsNum.textContent = currentQuizList.length;
    if (currentDomainTag) currentDomainTag.textContent = q.domain || 'CISSP 知識領域';
    if (currentQualityTag) {
      const isApproved = q.content_status === 'approved';
      currentQualityTag.textContent = isApproved ? 'QA 通過' : '待人工複核';
      currentQualityTag.classList.toggle('is-provisional', !isApproved);
    }

    const pct = ((idx + 1) / currentQuizList.length) * 100;
    if (quizProgressFill) quizProgressFill.style.width = `${pct}%`;

    // Prompt
    if (questionPrompt) questionPrompt.textContent = `${q.id}. ${q.q}`;
    if (questionEnPrompt) {
      questionEnPrompt.textContent = q.q_en || '';
      questionEnPrompt.style.display = isEnVisible && q.q_en ? 'block' : 'none';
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
      const optText = q[k] || '';
      const isSelected = (savedAns === letter);

      let extraClass = '';
      if (quizMode === 'instant' && savedAns) {
        if (letter === q.ans) extraClass = 'correct';
        else if (isSelected && savedAns !== q.ans) extraClass = 'wrong';
      } else if (isSelected) {
        extraClass = 'selected';
      }

      return `
        <div class="option-item ${extraClass}" data-letter="${letter}">
          <div class="opt-letter">${letter}</div>
          <div class="opt-text">${sanitizeHtml(optText)}</div>
        </div>
      `;
    }).join('');

    // Bind option click
    optionsContainer.querySelectorAll('.option-item').forEach(el => {
      el.addEventListener('click', () => {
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
    if (prevQuestionBtn) prevQuestionBtn.disabled = (idx === 0);
    const isLast = (idx === currentQuizList.length - 1);
    if (nextQuestionBtn) nextQuestionBtn.style.display = isLast ? 'none' : 'inline-flex';
    if (submitExamBtn) submitExamBtn.style.display = isLast ? 'inline-flex' : 'none';

    // Update Dock
    updateFloatingDock(q);
  }

  function handleOptionSelect(q, letter) {
    if (quizMode === 'instant' && currentAnswers[q.id]) {
      return; // Locked in instant mode once answered
    }

    currentAnswers[q.id] = letter;
    const isCorrect = (letter === q.ans);

    // Record stats
    Storage.recordAnswer(q.domain || 'Domain 1', isCorrect);

    if (!isCorrect) {
      Storage.addMistake(q.id);
    }

    if (quizMode === 'instant') {
      loadQuestion(currentIdx);
    } else {
      // Exam mode: update option UI and Dock
      optionsContainer.querySelectorAll('.option-item').forEach(el => {
        el.classList.toggle('selected', el.getAttribute('data-letter') === letter);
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

  if (dockNextBtn) {
    dockNextBtn.addEventListener('click', () => {
      if (currentIdx < currentQuizList.length - 1) {
        loadQuestion(currentIdx + 1);
      } else {
        finishQuiz();
      }
    });
  }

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
            <span class="opt-exp-text"><strong>${letter} ${isAns ? '正確理由' : '錯誤原因'}：</strong>${sanitizeHtml(optExp)}</span>
          </div>
        </div>
      `;
    }).join('');

    const detailedExplanation = q.detailed_exp || q.exp || '';
    const hasSeparateCitation = (q.exp && q.exp !== q.detailed_exp && !q.detailed_exp.includes(q.exp));

    if (expBodyText) {
      expBodyText.innerHTML = `
        <div class="exp-content">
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
              ${sanitizeHtml(detailedExplanation)}
            </div>
            ${hasSeparateCitation ? `
              <div class="detailed-box-ref" style="margin-top:10px;">
                <strong>📚 權威參考說明：</strong>${sanitizeHtml(q.exp)}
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
      if (currentIdx < currentQuizList.length - 1) loadQuestion(currentIdx + 1);
    });
  }

  if (toggleEnBtn) {
    toggleEnBtn.addEventListener('click', () => {
      isEnVisible = !isEnVisible;
      toggleEnBtn.classList.toggle('active', isEnVisible);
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

  if (submitExamBtn) {
    submitExamBtn.addEventListener('click', () => {
      finishQuiz();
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
      e.preventDefault();
      handleOptionSelect(q, keyMap[key]);
      return;
    }

    // Navigation shortcuts
    if (key === 'n' || key === 'N' || key === 'ArrowRight' || key === 'Enter') {
      e.preventDefault();
      if (currentIdx < currentQuizList.length - 1) {
        loadQuestion(currentIdx + 1);
      } else if (key === 'Enter') {
        finishQuiz();
      }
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
  function finishQuiz() {
    if (quizTimer) clearInterval(quizTimer);

    let correctCount = 0;
    const domainSummary = {};

    currentQuizList.forEach(q => {
      const userAns = currentAnswers[q.id];
      const isCorrect = (userAns === q.ans);
      if (isCorrect) correctCount++;

      const dom = q.domain || 'Domain 1';
      if (!domainSummary[dom]) domainSummary[dom] = { total: 0, correct: 0 };
      domainSummary[dom].total++;
      if (isCorrect) domainSummary[dom].correct++;
    });

    const total = currentQuizList.length;
    const scorePct = total > 0 ? Math.round((correctCount / total) * 100) : 0;

    if (resultScoreVal) resultScoreVal.textContent = `${scorePct} 分`;
    if (resultSubText) {
      const stats = Storage.getStats();
      const todayPct = stats.todayAnswered > 0 ? Math.round((stats.todayCorrect / stats.todayAnswered) * 100) : 0;
      resultSubText.innerHTML = `
        答對 <strong>${correctCount}</strong> 題 / 共 <strong>${total}</strong> 題 (本次得分 ${scorePct}%)<br>
        <span style="display:inline-block; margin-top:6px; color:#34d399; font-weight:600;">
          🌟 今日累積答對率：${todayPct}% (今日共答對 ${stats.todayCorrect}/${stats.todayAnswered} 題)
        </span>
      `;
    }

    if (resultDomainBreakdown) {
      resultDomainBreakdown.innerHTML = Object.entries(domainSummary).map(([d, stat]) => {
        const dPct = Math.round((stat.correct / stat.total) * 100);
        return `
          <div class="result-breakdown-item">
            <span><strong>${d}</strong></span>
            <span>${stat.correct}/${stat.total} (${dPct}%)</span>
          </div>
        `;
      }).join('');
    }

    // Build Exam Review List
    const reviewList = document.getElementById('examReviewList');
    if (reviewList) {
      reviewList.innerHTML = currentQuizList.map(q => createQuestionReviewCardHtml(q, {
        userAns: currentAnswers[q.id],
        showBookmarkBtn: true
      })).join('');
      bindCardActions(reviewList);
    }

    const reviewContainer = document.getElementById('examReviewContainer');
    if (reviewContainer) reviewContainer.style.display = 'none';

    switchView('quiz-result');
  }

  if (reviewExamQuestionsBtn) {
    reviewExamQuestionsBtn.addEventListener('click', () => {
      const reviewContainer = document.getElementById('examReviewContainer');
      if (reviewContainer) {
        reviewContainer.style.display = reviewContainer.style.display === 'none' ? 'block' : 'none';
      }
    });
  }

  /* Helper to create card HTML */
  function createQuestionReviewCardHtml(q, options = {}) {
    const { userAns = null, isMistakeView = false, showBookmarkBtn = true } = options;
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
              <span class="opt-exp-text"><strong>${letter} ${isCorrect ? '正確理由' : '錯誤原因'}：</strong>${sanitizeHtml(optExp)}</span>
            </div>
          ` : ''}
        </div>
      `;
    }).join('');

    const detailedExplanation = q.detailed_exp || q.exp || '';
    const hasSeparateCitation = (q.exp && q.exp !== q.detailed_exp && !q.detailed_exp.includes(q.exp));

    return `
      <div class="mistake-card card" id="card-q-${q.id}" data-id="${q.id}">
        <div class="mistake-header">
          <div class="mistake-meta">
            <span class="q-badge">#${q.id}</span>
            <span class="domain-pill">${sanitizeHtml(q.domain)}</span>
            <span class="quality-pill ${q.content_status === 'approved' ? '' : 'is-provisional'}">${q.content_status === 'approved' ? 'QA 通過' : '待人工複核'}</span>
            ${isMistakeView && isTodayMistake ? `<span class="today-chip"><i class="fa-solid fa-bolt"></i> 今日新增</span>` : ''}
          </div>
          <div class="mistake-actions">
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
            ${sanitizeHtml(detailedExplanation)}
          </div>
          ${hasSeparateCitation ? `
            <div class="detailed-box-ref">
              <strong>📚 權威參考說明：</strong>${sanitizeHtml(q.exp)}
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

  function renderAnalyticsView() {
    const grid = document.getElementById('domainsAnalyticsGrid');
    if (!grid) return;

    const stats = Storage.getStats();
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

    grid.innerHTML = domains.map(d => {
      const dStat = stats.domainStats[d] || { answered: 0, correct: 0 };
      const pct = dStat.answered > 0 ? Math.round((dStat.correct / dStat.answered) * 100) : 0;

      return `
        <div style="background:var(--bg-main); border:1px solid var(--border-color); padding:16px; border-radius:12px; margin-bottom:12px;">
          <div style="display:flex; justify-content:space-between; font-size:0.9rem; margin-bottom:6px;">
            <span><strong>${d}</strong></span>
            <span>答對率：<strong style="color:${pct >= 70 ? 'var(--color-success)' : 'var(--color-danger)'}">${pct}%</strong> (${dStat.correct}/${dStat.answered})</span>
          </div>
          <div style="height:8px; background:#111; border-radius:99px; overflow:hidden;">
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
        mistakes: Storage.getMistakes(),
        mistakeRecords: Storage.getMistakeRecords(),
        bookmarks: Storage.getBookmarks(),
        stats: Storage.getStats()
      };

      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cissp_study_backup_${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      showToast('🎉 成功匯出學習進度 JSON 備份檔！');
    });
  }

  if (importFileInput) {
    importFileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;

      const reader = new FileReader();
      reader.onload = (event) => {
        try {
          const data = JSON.parse(event.target.result);
          if (data.mistakes) Storage.saveMistakes(data.mistakes, data.mistakeRecords || null);
          if (data.bookmarks) Storage.saveBookmarks(data.bookmarks);
          if (data.stats) Storage.saveStats(data.stats);

          updateBadges();
          renderStatsOverview();
          backupModal.classList.remove('active');
          showToast('✨ 成功匯入學習進度！');
        } catch (err) {
          showToast('⚠️ 無法解析備份檔，格式不符');
        }
      };
      reader.readAsText(file);
    });
  }

  /* ==========================================
     12. SANITIZE & TOAST
     ========================================== */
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
