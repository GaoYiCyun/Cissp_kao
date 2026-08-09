(() => {
    const form = document.querySelector('.filters');
    if (!form) return;

    const answerMode = form.querySelector('[data-answer-mode]');
    const focusMode = form.querySelector('[data-focus-mode]');
    const groups = {
        count: form.querySelector('[data-filter-group="count"]'),
        mistakeScope: form.querySelector('[data-filter-group="mistake-scope"]'),
        historyWindow: form.querySelector('[data-filter-group="history-window"]'),
        streak: form.querySelector('[data-filter-group="streak"]'),
    };

    const toggle = (node, show) => {
        if (!node) return;
        node.hidden = !show;
        node.querySelectorAll('select, input').forEach((field) => {
            field.disabled = !show;
        });
    };

    const syncFilters = () => {
        const answer = answerMode ? answerMode.value : 'instant';
        const focus = focusMode ? focusMode.value : 'random';
        toggle(groups.count, answer !== 'instant');
        toggle(groups.mistakeScope, focus === 'frequent_mistakes');
        toggle(groups.historyWindow, focus !== 'random');
        toggle(groups.streak, focus === 'frequent_mistakes' || focus === 'most_seen');
    };

    answerMode?.addEventListener('change', syncFilters);
    focusMode?.addEventListener('change', syncFilters);
    syncFilters();
})();
