/**
 * CISSP Practice Hub - Static Single-Page Application (SPA) Engine
 * LocalStorage Persistence, Quiz Engine & Analytics
 */

document.addEventListener('DOMContentLoaded', () => {

  /* ==========================================
     1. LOCALSTORAGE PERSISTENCE ENGINE
     ========================================== */
  const Storage = {
    KEY_MISTAKES: 'cissp_mistakes',
    KEY_BOOKMARKS: 'cissp_bookmarks',
    KEY_STATS: 'cissp_stats',

    getMistakes() {
      return JSON.parse(localStorage.getItem(this.KEY_MISTAKES)) || [];
    },
    saveMistakes(list) {
      localStorage.setItem(this.KEY_MISTAKES, JSON.stringify(list));
      updateBadges();
    },
    addMistake(id) {
      const list = this.getMistakes();
      if (!list.includes(id)) {
        list.push(id);
        this.saveMistakes(list);
      }
    },
    removeMistake(id) {
      let list = this.getMistakes();
      list = list.filter(item => item !== id);
      this.saveMistakes(list);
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
      const def = {
        totalAnswered: 0,
        totalCorrect: 0,
        streak: 1,
        lastDate: new Date().toDateString(),
        domainStats: {}
      };
      return JSON.parse(localStorage.getItem(this.KEY_STATS)) || def;
    },
    saveStats(stats) {
      localStorage.setItem(this.KEY_STATS, JSON.stringify(stats));
      renderStatsOverview();
    },
    recordAnswer(domain, isCorrect) {
      const stats = this.getStats();
      stats.totalAnswered += 1;
      if (isCorrect) stats.totalCorrect += 1;

      // Streak calculation
      const today = new Date().toDateString();
      if (stats.lastDate !== today) {
        stats.streak += 1;
        stats.lastDate = today;
      }

      // Domain Stats
      if (!stats.domainStats[domain]) {
        stats.domainStats[domain] = { answered: 0, correct: 0 };
      }
      stats.domainStats[domain].answered += 1;
      if (isCorrect) stats.domainStats[domain].correct += 1;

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

  /* ==========================================
     3. DOM ELEMENTS
     ========================================== */
  const viewPanels = document.querySelectorAll('.view-panel');
  const navBtns = document.querySelectorAll('.nav-btn[data-view]');
  const mistakeBadge = document.getElementById('mistakeBadge');
  const bookmarkBadge = document.getElementById('bookmarkBadge');

  const setupDomain = document.getElementById('setupDomain');
  const countBtns = document.querySelectorAll('#countOptions .pill-btn');
  const startQuizBtn = document.getElementById('startQuizBtn');
  const practiceMistakesBtn = document.getElementById('practiceMistakesBtn');

  // Quiz Room Elements
  const currentQuestionNum = document.getElementById('currentQuestionNum');
  const totalQuestionsNum = document.getElementById('totalQuestionsNum');
  const currentDomainTag = document.getElementById('currentDomainTag');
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

  // Result Elements
  const resultScoreVal = document.getElementById('resultScoreVal');
  const resultSubText = document.getElementById('resultSubText');
  const resultDomainBreakdown = document.getElementById('resultDomainBreakdown');
  const restartQuizBtn = document.getElementById('restartQuizBtn');
  const reviewExamQuestionsBtn = document.getElementById('reviewExamQuestionsBtn');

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
      allQuestions = data;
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
    const bookmarks = Storage.getBookmarks();
    if (mistakeBadge) mistakeBadge.textContent = mistakes.length;
    if (bookmarkBadge) bookmarkBadge.textContent = bookmarks.length;
    const mistakeCountText = document.getElementById('mistakeCountText');
    if (mistakeCountText) mistakeCountText.textContent = mistakes.length;
  }

  function renderStatsOverview() {
    const stats = Storage.getStats();
    const mistakes = Storage.getMistakes();

    const statStreak = document.getElementById('statStreak');
    const statAccuracy = document.getElementById('statAccuracy');
    const statTotalAnswered = document.getElementById('statTotalAnswered');
    const statMistakeCount = document.getElementById('statMistakeCount');

    if (statStreak) statStreak.textContent = `${stats.streak} 天`;
    if (statTotalAnswered) statTotalAnswered.textContent = `${stats.totalAnswered} 題`;
    if (statMistakeCount) statMistakeCount.textContent = `${mistakes.length} 題`;

    if (statAccuracy) {
      const pct = stats.totalAnswered > 0 ? Math.round((stats.totalCorrect / stats.totalAnswered) * 100) : 0;
      statAccuracy.textContent = `${pct}%`;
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

  function startQuiz(domainFilter, count, mode) {
    let pool = allQuestions;
    if (domainFilter !== 'ALL') {
      pool = pool.filter(q => q.domain.includes(domainFilter));
    }

    if (pool.length === 0) {
      showToast('⚠️ 該領域目前無對應題目');
      return;
    }

    // Shuffle pool
    const shuffled = [...pool].sort(() => Math.random() - 0.5);
    const selectedList = shuffled.slice(0, count);

    startQuizCustomList(selectedList, mode, domainFilter === 'ALL' ? '全領域測驗' : domainFilter);
  }

  function startQuizCustomList(list, mode, titleLabel) {
    currentQuizList = list;
    currentIdx = 0;
    currentAnswers = {};
    quizMode = mode;
    secondsElapsed = 0;
    isEnVisible = false;

    if (quizTimer) clearInterval(quizTimer);
    quizTimer = setInterval(() => {
      secondsElapsed++;
      const mins = Math.floor(secondsElapsed / 60).toString().padStart(2, '0');
      const secs = (secondsElapsed % 60).toString().padStart(2, '0');
      if (quizTimerText) quizTimerText.textContent = `${mins}:${secs}`;
    }, 1000);

    switchView('quiz-room');
    renderCurrentQuestion();
  }

  function renderCurrentQuestion() {
    if (currentQuizList.length === 0) return;
    const q = currentQuizList[currentIdx];

    currentQuestionNum.textContent = currentIdx + 1;
    totalQuestionsNum.textContent = currentQuizList.length;
    currentDomainTag.textContent = q.domain;
    
    const pct = ((currentIdx + 1) / currentQuizList.length) * 100;
    quizProgressFill.style.width = `${pct}%`;

    questionPrompt.textContent = `${q.id}. ${q.q}`;
    questionEnPrompt.textContent = q.q_en || '無英文對照';
    questionEnPrompt.style.display = isEnVisible ? 'block' : 'none';

    // Bookmark status
    const bookmarks = Storage.getBookmarks();
    if (bookmarks.includes(q.id)) {
      bookmarkToggleBtn.classList.add('active');
      bookmarkToggleBtn.innerHTML = '<i class="fa-solid fa-bookmark"></i> 已收藏';
    } else {
      bookmarkToggleBtn.classList.remove('active');
      bookmarkToggleBtn.innerHTML = '<i class="fa-regular fa-bookmark"></i> 收藏';
    }

    // Render Options
    const opts = [
      { key: 'A', text: q.a },
      { key: 'B', text: q.b },
      { key: 'C', text: q.c },
      { key: 'D', text: q.d }
    ];

    optionsContainer.innerHTML = '';
    explanationBox.style.display = 'none';

    opts.forEach(opt => {
      const btn = document.createElement('button');
      btn.className = 'option-btn';
      if (currentAnswers[q.id] === opt.key) {
        btn.classList.add('selected');
      }

      btn.innerHTML = `
        <span class="opt-key">${opt.key}</span>
        <span style="flex:1;">${sanitizeHtml(opt.text)}</span>
      `;

      btn.addEventListener('click', () => handleOptionSelect(opt.key));
      optionsContainer.appendChild(btn);
    });

    // Handle Instant Mode Previous Answer
    if (quizMode === 'instant' && currentAnswers[q.id]) {
      showInstantExplanation(q, currentAnswers[q.id]);
    }

    // Navigation buttons
    prevQuestionBtn.disabled = currentIdx === 0;

    if (currentIdx === currentQuizList.length - 1) {
      nextQuestionBtn.style.display = quizMode === 'exam' ? 'none' : 'inline-flex';
      submitExamBtn.style.display = quizMode === 'exam' ? 'inline-flex' : 'none';
    } else {
      nextQuestionBtn.style.display = 'inline-flex';
      submitExamBtn.style.display = 'none';
    }
  }

  function handleOptionSelect(key) {
    const q = currentQuizList[currentIdx];
    currentAnswers[q.id] = key;

    // Highlight Option
    const optionBtns = optionsContainer.querySelectorAll('.option-btn');
    optionBtns.forEach(btn => {
      const optKey = btn.querySelector('.opt-key').textContent;
      if (optKey === key) btn.classList.add('selected');
      else btn.classList.remove('selected');
    });

    if (quizMode === 'instant') {
      const isCorrect = (key === q.ans);
      Storage.recordAnswer(q.domain, isCorrect);

      if (isCorrect) {
        Storage.removeMistake(q.id);
      } else {
        Storage.addMistake(q.id);
      }

      showInstantExplanation(q, key);
    }
  }

  function showInstantExplanation(q, userKey) {
    const isCorrect = (userKey === q.ans);
    const optionBtns = optionsContainer.querySelectorAll('.option-btn');

    optionBtns.forEach(btn => {
      btn.disabled = true;
      const optKey = btn.querySelector('.opt-key').textContent;
      if (optKey === q.ans) {
        btn.classList.add('correct');
      } else if (optKey === userKey && !isCorrect) {
        btn.classList.add('wrong');
      }
    });

    const correctText = q[q.ans.toLowerCase()] || '';
    expResultText.innerHTML = isCorrect
      ? `🎉 回答正確！ 正確答案為：<strong style="color:var(--color-success);">${q.ans}. ${sanitizeHtml(correctText)}</strong>`
      : `❌ 回答錯誤（你的選擇：<strong>${userKey}</strong>，正確答案為：<strong style="color:var(--color-success);">${q.ans}. ${sanitizeHtml(correctText)}</strong>）`;
    expHeader.style.color = isCorrect ? 'var(--color-success)' : 'var(--color-danger)';

    // Option breakdowns
    const letters = ['A', 'B', 'C', 'D'];
    const optBreakdownHtml = letters.map(letter => {
      const optExp = q['opt_' + letter.toLowerCase() + '_exp'];
      const optText = q[letter.toLowerCase()];
      if (!optText || !optExp) return '';
      const isThisCorrect = (letter === q.ans);
      return `
        <div class="opt-exp-tag ${isThisCorrect ? 'opt-exp-correct' : 'opt-exp-wrong'}" style="margin: 6px 0;">
          <span class="opt-exp-icon">${isThisCorrect ? '✅' : '❌'}</span>
          <span class="opt-exp-text"><strong>${letter}. ${sanitizeHtml(optText)}</strong> — <em>${isThisCorrect ? '正確理由' : '錯誤原因'}</em>：${sanitizeHtml(optExp)}</span>
        </div>
      `;
    }).join('');

    const detailedExp = q.detailed_exp || q.exp || '';
    const hasSeparateCitation = (q.exp && q.exp !== q.detailed_exp && !q.detailed_exp.includes(q.exp));

    expBodyText.innerHTML = `
      ${optBreakdownHtml ? `<div style="margin-bottom:14px;"><strong style="color:var(--text-main);">📌 各選項對錯深入分析：</strong>${optBreakdownHtml}</div>` : ''}
      <div style="margin-top:12px;">
        <strong style="color:var(--color-gold);"><i class="fa-solid fa-lightbulb"></i> 破題關鍵與深入觀念剖析：</strong>
        <div style="margin-top:6px; line-height:1.65; color:var(--text-main); white-space:pre-line;">${sanitizeHtml(detailedExp)}</div>
      </div>
      ${hasSeparateCitation ? `
        <div style="margin-top:10px; font-size:0.85rem; color:var(--text-muted); border-top:1px dashed var(--border-color); padding-top:8px;">
          <strong>📚 權威參考來源：</strong>${sanitizeHtml(q.exp)}
        </div>
      ` : ''}
    `;
    explanationBox.style.display = 'block';
  }

  // Next / Prev Buttons
  if (prevQuestionBtn) {
    prevQuestionBtn.addEventListener('click', () => {
      if (currentIdx > 0) {
        currentIdx--;
        renderCurrentQuestion();
      }
    });
  }

  if (nextQuestionBtn) {
    nextQuestionBtn.addEventListener('click', () => {
      if (currentIdx < currentQuizList.length - 1) {
        currentIdx++;
        renderCurrentQuestion();
      }
    });
  }

  if (toggleEnBtn) {
    toggleEnBtn.addEventListener('click', () => {
      isEnVisible = !isEnVisible;
      questionEnPrompt.style.display = isEnVisible ? 'block' : 'none';
      toggleEnBtn.classList.toggle('active', isEnVisible);
    });
  }

  if (bookmarkToggleBtn) {
    bookmarkToggleBtn.addEventListener('click', () => {
      const q = currentQuizList[currentIdx];
      const isBookmarked = Storage.toggleBookmark(q.id);
      bookmarkToggleBtn.classList.toggle('active', isBookmarked);
      bookmarkToggleBtn.innerHTML = isBookmarked
        ? '<i class="fa-solid fa-bookmark"></i> 已收藏'
        : '<i class="fa-regular fa-bookmark"></i> 收藏';
    });
  }

  /* ==========================================
     7. EXAM SUBMISSION & RESULTS
     ========================================== */
  if (submitExamBtn) {
    submitExamBtn.addEventListener('click', finishExam);
  }

  function finishExam() {
    if (quizTimer) clearInterval(quizTimer);

    let score = 0;
    const breakdown = {};

    currentQuizList.forEach(q => {
      const userAns = currentAnswers[q.id];
      const isCorrect = (userAns === q.ans);

      Storage.recordAnswer(q.domain, isCorrect);

      if (isCorrect) {
        score++;
        Storage.removeMistake(q.id);
      } else {
        Storage.addMistake(q.id);
      }

      if (!breakdown[q.domain]) breakdown[q.domain] = { total: 0, correct: 0 };
      breakdown[q.domain].total++;
      if (isCorrect) breakdown[q.domain].correct++;
    });

    const pct = Math.round((score / currentQuizList.length) * 100);

    resultScoreVal.textContent = `${pct} 分`;
    resultSubText.textContent = `答對 ${score} 題 / 共 ${currentQuizList.length} 題 (正確率 ${pct}%)`;

    resultDomainBreakdown.innerHTML = Object.keys(breakdown).map(d => `
      <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
        <span>${d}</span>
        <strong>${breakdown[d].correct} / ${breakdown[d].total} (${Math.round((breakdown[d].correct/breakdown[d].total)*100)}%)</strong>
      </div>
    `).join('');

    // Reset exam review container state
    const reviewContainer = document.getElementById('examReviewContainer');
    if (reviewContainer) reviewContainer.style.display = 'none';
    if (reviewExamQuestionsBtn) reviewExamQuestionsBtn.innerHTML = '<i class="fa-solid fa-list-check"></i> 逐題檢視解析';

    switchView('quiz-result');
  }

  if (reviewExamQuestionsBtn) {
    reviewExamQuestionsBtn.addEventListener('click', () => {
      const container = document.getElementById('examReviewContainer');
      const listEl = document.getElementById('examReviewList');
      if (!container || !listEl) return;

      if (container.style.display === 'block') {
        container.style.display = 'none';
        reviewExamQuestionsBtn.innerHTML = '<i class="fa-solid fa-list-check"></i> 逐題檢視解析';
        return;
      }

      listEl.innerHTML = currentQuizList.map(q => {
        const userSelected = currentAnswers[q.id] || '未作答';
        return createQuestionReviewCardHtml(q, {
          isMistakeView: false,
          userSelected: userSelected,
          showBookmarkBtn: true
        });
      }).join('');

      bindCardActions(listEl);
      container.style.display = 'block';
      reviewExamQuestionsBtn.innerHTML = '<i class="fa-solid fa-eye-slash"></i> 收合題目解析';
      container.scrollIntoView({ behavior: 'smooth' });
    });
  }

  if (restartQuizBtn) {
    restartQuizBtn.addEventListener('click', () => switchView('quiz-setup'));
  }

  /* ==========================================
     8. REUSABLE CARD RENDERER & ACTIONS
     ========================================== */
  function createQuestionReviewCardHtml(q, config = {}) {
    const {
      isMistakeView = false,
      userSelected = null,
      showBookmarkBtn = true
    } = config;

    const bookmarks = Storage.getBookmarks();
    const isBookmarked = bookmarks.includes(q.id);
    const correctLetter = (q.ans || '').trim().toUpperCase();
    const correctText = q[correctLetter.toLowerCase()] || '';

    // Render options A, B, C, D
    const letters = ['A', 'B', 'C', 'D'];
    const optionsHtml = letters.map(letter => {
      const optText = q[letter.toLowerCase()];
      if (!optText) return '';

      const isCorrect = (letter === correctLetter);
      const isUserChoice = (userSelected && letter === userSelected);
      const isSelectedWrong = (isUserChoice && !isCorrect);

      let cardClass = 'mistake-opt-card';
      if (isCorrect) cardClass += ' is-correct';
      if (isSelectedWrong) cardClass += ' is-selected-wrong';

      let keyClass = 'opt-key';
      if (isCorrect) keyClass += ' correct-key';
      else if (isSelectedWrong) keyClass += ' wrong-key';

      const optExp = q['opt_' + letter.toLowerCase() + '_exp'];

      return `
        <div class="${cardClass}">
          <div class="opt-main-row">
            <span class="${keyClass}">${letter}</span>
            <span class="opt-text">${sanitizeHtml(optText)}</span>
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
     9. MISTAKES & BOOKMARKS VIEWS
     ========================================== */
  function renderMistakesView() {
    const listEl = document.getElementById('mistakesList');
    if (!listEl) return;

    const domainFilter = document.getElementById('mistakesDomainFilter');
    const searchInput = document.getElementById('mistakesSearchInput');

    const selectedDomain = domainFilter ? domainFilter.value : 'ALL';
    const query = searchInput ? searchInput.value.trim().toLowerCase() : '';

    const mistakes = Storage.getMistakes();
    let items = allQuestions.filter(q => mistakes.includes(q.id));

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
      if (mistakes.length === 0) {
        listEl.innerHTML = `<div style="text-align:center; padding:40px; color:#888;">🎉 太厲害了！目前沒有任何錯題紀錄。</div>`;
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
            <span>答對率：<strong>${pct}%</strong> (${dStat.correct}/${dStat.answered})</span>
          </div>
          <div style="height:8px; background:#111; border-radius:99px; overflow:hidden;">
            <div style="height:100%; width:${pct}%; background:var(--color-gold); border-radius:99px;"></div>
          </div>
        </div>
      `;
    }).join('');
  }

  /* ==========================================
     9. BACKUP & RESTORE DATA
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
          if (data.mistakes) Storage.saveMistakes(data.mistakes);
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
     10. SANITIZE & TOAST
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
