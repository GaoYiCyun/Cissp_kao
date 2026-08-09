(() => {
    const shell = document.querySelector('[data-quick-shell]');
    if (!shell) return;

    const isFeedback = shell.dataset.feedbackState === '1';
    const answerInputs = [...shell.querySelectorAll('input[type="radio"]')];

    const syncSelectionState = () => {
        const checked = shell.querySelector('input[type="radio"]:checked');
        shell.querySelectorAll('[data-answer-option]').forEach((card) => {
            const input = card.querySelector('input[type="radio"]');
            card.classList.toggle('is-selected', Boolean(checked) && input === checked);
        });
    };

    answerInputs.forEach((input) => input.addEventListener('change', syncSelectionState));
    syncSelectionState();

    document.addEventListener('keydown', (event) => {
        const tag = document.activeElement?.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

        if (!isFeedback) {
            const optionKey = ({'1': 'A', '2': 'B', '3': 'C', '4': 'D'}[event.key] || event.key.toUpperCase());
            if (['A', 'B', 'C', 'D'].includes(optionKey)) {
                const input = shell.querySelector(`input[type="radio"][value="${optionKey}"]`);
                if (input) {
                    input.checked = true;
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                    event.preventDefault();
                }
                return;
            }
            if (event.key.toUpperCase() === 'U') {
                const checkbox = shell.querySelector('[data-uncertain-toggle]');
                if (checkbox) {
                    checkbox.checked = !checkbox.checked;
                    checkbox.dispatchEvent(new Event('change', { bubbles: true }));
                    event.preventDefault();
                }
                return;
            }
            if (event.key === 'Enter') {
                const form = shell.querySelector('[data-quick-form]');
                const checked = shell.querySelector('input[type="radio"]:checked');
                if (form && checked) {
                    form.requestSubmit(form.querySelector('button[name="action"][value="answer"]'));
                    event.preventDefault();
                }
            }
            return;
        }

        if (event.key.toUpperCase() === 'N' || event.key === 'Enter') {
            const nextButton = shell.querySelector('button[name="action"][value="next"]');
            if (nextButton) {
                nextButton.form?.requestSubmit(nextButton);
                event.preventDefault();
            }
            return;
        }
        if (event.key.toUpperCase() === 'F') {
            const finishButton = shell.querySelector('button[name="action"][value="finish"]');
            if (finishButton) {
                finishButton.form?.requestSubmit(finishButton);
                event.preventDefault();
            }
        }
    });
})();
