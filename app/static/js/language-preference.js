(() => {
    const select = document.querySelector('[data-language-mode-select]');
    if (!select) return;

    const allowedModes = new Set(['zh', 'bilingual', 'en']);
    const storedMode = window.localStorage.getItem('cissp-language-mode');
    const initialMode = allowedModes.has(storedMode) ? storedMode : 'bilingual';

    const applyMode = (mode) => {
        const safeMode = allowedModes.has(mode) ? mode : 'bilingual';
        document.body.dataset.languageMode = safeMode;
        select.value = safeMode;
        window.localStorage.setItem('cissp-language-mode', safeMode);
    };

    select.addEventListener('change', () => applyMode(select.value));
    applyMode(initialMode);
})();
