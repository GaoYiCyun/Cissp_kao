(() => {
    const form = document.querySelector('.quiz-form');
    if (!form) return;

    const answerSheetItems = [...form.querySelectorAll('.answer-sheet-item')];
    const answeredCountNodes = [...form.querySelectorAll('[data-answered-count]')];
    const remainingCountNodes = [
        ...form.querySelectorAll('[data-remaining-count]'),
        ...form.querySelectorAll('[data-remaining-count-inline]'),
    ];
    const progressNodes = [...form.querySelectorAll('[data-progress-label]')];
    const totalQuestions = Number(form.dataset.totalQuestions || answerSheetItems.length || 0);

    const syncAnswerSheet = () => {
        const answeredTokens = new Set(
            [...form.querySelectorAll('input[type="radio"]:checked')].map((input) => input.name.replace(/^q_/, ''))
        );
        const answeredCount = answeredTokens.size;
        const remainingCount = Math.max(totalQuestions - answeredCount, 0);
        const progress = totalQuestions ? Math.round((answeredCount / totalQuestions) * 100) : 0;

        answerSheetItems.forEach((item) => {
            item.classList.toggle('is-answered', answeredTokens.has(item.dataset.questionToken));
        });
        answeredCountNodes.forEach((node) => { node.textContent = String(answeredCount); });
        remainingCountNodes.forEach((node) => { node.textContent = String(remainingCount); });
        progressNodes.forEach((node) => { node.textContent = `${progress}%`; });
    };

    form.addEventListener('change', syncAnswerSheet);
    syncAnswerSheet();
})();
