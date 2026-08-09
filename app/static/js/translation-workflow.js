(function () {
    "use strict";

    const root = document.querySelector("[data-translation-workflow]");
    if (!root) return;

    const number = new Intl.NumberFormat("en-US");
    const message = root.querySelector("[data-workflow-message]");
    const statusNode = root.querySelector("[data-run-status]");
    let status = root.dataset.status;
    let stopped = false;
    let consecutiveErrors = 0;

    function setText(selector, value) {
        const node = root.querySelector(selector);
        if (node) node.textContent = value;
    }

    function setHidden(selector, hidden) {
        const node = root.querySelector(selector);
        if (node) node.hidden = hidden;
    }

    function usd(value) {
        return `US$${Number(value || 0).toFixed(6)}`;
    }

    function twd(value) {
        return `NT$${Number(value || 0).toFixed(4)}`;
    }

    function updatePhase(phase, payload) {
        const usage = (payload.usage_by_phase || {})[phase] || {};
        setText(`[data-phase-total="${phase}"]`, number.format(usage.total_tokens || 0));
        setText(`[data-phase-input="${phase}"]`, number.format(usage.input_tokens || 0));
        setText(`[data-phase-cached="${phase}"]`, number.format(usage.cached_input_tokens || 0));
        setText(`[data-phase-output="${phase}"]`, number.format(usage.output_tokens || 0));
        setText(`[data-phase-cost="${phase}"]`, usd((payload.cost_by_phase || {})[phase]));
        setText(`[data-phase-cost-twd="${phase}"]`, twd((payload.cost_by_phase_twd || {})[phase]));
        const missing = payload.forecast_missing_basis_phases || [];
        const waiting = missing.includes(phase);
        setText(`[data-phase-projected-usd="${phase}"]`, usd((payload.projected_cost_by_phase || {})[phase]));
        setText(`[data-phase-projected-twd="${phase}"]`, twd((payload.projected_cost_by_phase_twd || {})[phase]));
        setHidden(`[data-phase-projected-usd="${phase}"]`, waiting);
        setHidden(`[data-phase-projected-twd="${phase}"]`, waiting);
        setHidden(`[data-phase-projected-wait="${phase}"]`, !waiting);
    }

    function update(payload) {
        status = payload.status;
        setText("[data-run-status]", status);
        setText("[data-generated-count]", payload.generated_count);
        setText("[data-reviewed-count]", `${payload.reviewed_count} / ${payload.total_items}`);
        setText("[data-input-tokens]", number.format(payload.usage.input_tokens || 0));
        setText("[data-cached-tokens]", number.format(payload.usage.cached_input_tokens || 0));
        setText("[data-output-tokens]", number.format(payload.usage.output_tokens || 0));
        setText("[data-total-tokens]", number.format(payload.usage.total_tokens || 0));
        setText("[data-actual-cost-usd]", usd(payload.actual_cost_usd));
        setText("[data-actual-cost-twd]", `約 ${twd(payload.actual_cost_twd)}`);
        setText("[data-translator-cost]", usd((payload.cost_by_model || {})[root.dataset.translatorModel]));
        setText("[data-reviewer-cost]", usd((payload.cost_by_model || {})[root.dataset.reviewerModel]));
        setText("[data-usd-twd-rate]", Number((payload.currency || {}).usd_twd_rate || 0).toFixed(4));
        ["translation", "initial_review", "repair", "re_review"].forEach((phase) => updatePhase(phase, payload));
        if (payload.projected_total_cost_usd !== null && payload.projected_total_cost_usd !== undefined) {
            const missing = payload.forecast_missing_basis_phases || [];
            const completeForecast = missing.length === 0;
            setText("[data-forecast-label]", completeForecast ? "預估全部完成" : "初翻暫估（尚非全案）");
            setText("[data-forecast-cost-usd]", usd(payload.projected_total_cost_usd));
            setText("[data-forecast-cost-twd]", `約 ${twd(payload.projected_total_cost_twd)}`);
            setText(
                "[data-remaining-cost-usd]",
                completeForecast ? usd(payload.projected_remaining_cost_usd) : "等待首批審核"
            );
            setText(
                "[data-remaining-cost-twd]",
                completeForecast ? `約 ${twd(payload.projected_remaining_cost_twd)}` : ""
            );
            setText(
                "[data-forecast-basis]",
                completeForecast
                    ? `依生成 ${payload.generated_count} 題、審核 ${payload.reviewed_count} 題外推全庫`
                    : "尚未納入初審、修復與複審，首批審完後自動更新"
            );
        }
        const progress = root.querySelector("[data-run-progress]");
        if (progress) progress.value = payload.generated_count;
        if (message) {
            message.textContent = `第 ${payload.batch_number || 1} 批：已生成 ${payload.batch_item_count}/${payload.batch_size} 題；累積 ${payload.generated_count}/${payload.total_items} 題。`;
        }
    }

    async function generateLoop() {
        if (status === "awaiting_review") {
            autoReviewLoop();
            return;
        }
        if (!(["ready", "generating"].includes(status)) || stopped) return;
        if (message) message.textContent = "正在呼叫模型生成下一題，請保持此頁開啟…";
        try {
            const response = await fetch(root.dataset.generateUrl, {
                method: "POST",
                headers: {
                    "Accept": "application/json",
                    "X-CSRF-Token": root.dataset.csrfToken,
                },
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
            consecutiveErrors = 0;
            update(payload);
            if (payload.status === "awaiting_review") {
                window.setTimeout(autoReviewLoop, 250);
                return;
            }
            if (payload.status === "completed") {
                stopped = true;
                window.location.reload();
                return;
            }
            window.setTimeout(generateLoop, 250);
        } catch (error) {
            consecutiveErrors += 1;
            if (consecutiveErrors <= 3) {
                const delay = consecutiveErrors * 5000;
                if (message) message.textContent = `生成暫時失敗：${error.message}。${delay / 1000} 秒後自動重試（${consecutiveErrors}/3）。`;
                window.setTimeout(generateLoop, delay);
                return;
            }
            stopped = true;
            if (message) message.textContent = `連續失敗三次後暫停：${error.message}。重新整理頁面可從中斷處繼續。`;
            if (statusNode) statusNode.textContent = "paused_on_error";
        }
    }

    async function autoReviewLoop() {
        if (status !== "awaiting_review" || stopped) return;
        if (message) message.textContent = "Sol 審核 Agent 正在檢查本批；有問題時會自動修復並複審…";
        try {
            const response = await fetch(root.dataset.autoReviewUrl, {
                method: "POST",
                headers: {
                    "Accept": "application/json",
                    "X-CSRF-Token": root.dataset.csrfToken,
                },
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
            consecutiveErrors = 0;
            update(payload);
            if (message) {
                message.textContent = `第 ${payload.batch_number} 批審核完成：核准 ${payload.batch_approved} 題、退回 ${payload.batch_rejected} 題。即將繼續。`;
            }
            if (payload.status === "completed") {
                stopped = true;
                window.location.reload();
                return;
            }
            window.setTimeout(generateLoop, 500);
        } catch (error) {
            consecutiveErrors += 1;
            if (consecutiveErrors <= 3) {
                const delay = consecutiveErrors * 5000;
                if (message) message.textContent = `審核暫時失敗：${error.message}。${delay / 1000} 秒後自動重試（${consecutiveErrors}/3）。`;
                window.setTimeout(autoReviewLoop, delay);
                return;
            }
            stopped = true;
            if (message) message.textContent = `自動審核連續失敗三次後暫停：${error.message}。重新整理頁面會從本批繼續。`;
            if (statusNode) statusNode.textContent = "paused_on_error";
        }
    }

    generateLoop();
})();
