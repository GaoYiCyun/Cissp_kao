(() => {
    const filterRoot = document.querySelector('[data-review-filters]');
    if (!filterRoot) return;

    const buttons = [...filterRoot.querySelectorAll('[data-filter-mode]')];
    const cards = [...document.querySelectorAll('[data-result-card]')];
    const applyFilter = (mode) => {
        buttons.forEach((button) => {
            const active = button.dataset.filterMode === mode;
            button.classList.toggle('mode-chip-active', active);
            button.setAttribute('aria-pressed', String(active));
        });
        cards.forEach((card) => {
            const isCorrect = card.dataset.isCorrect === '1';
            const isUncertain = card.dataset.isUncertain === '1';
            const needsReview = card.dataset.needsReview === '1';
            let visible = true;
            if (mode === 'incorrect') visible = !isCorrect;
            if (mode === 'uncertain') visible = isUncertain;
            if (mode === 'review') visible = needsReview;
            card.hidden = !visible;
        });
    };
    buttons.forEach((button) => {
        button.addEventListener('click', () => applyFilter(button.dataset.filterMode));
    });
    applyFilter('all');
})();
