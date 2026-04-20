/* ═══════════════════════════════════════════════════════════════════
   SecureMailAI — Application Logic
   ═══════════════════════════════════════════════════════════════════ */

(() => {
    "use strict";

    // ── Constants ────────────────────────────────────────────────
    const API = {
        classify:    "/api/classify",
        promptCheck: "/api/prompt-check",
        chat:        "/api/chat",
        health:      "/api/health",
    };

    const SAMPLES = {
        spam: `Dear Customer,\n\nCongratulations! You have been selected as the lucky winner of our $1,000,000 prize draw! To claim your reward, click the link below immediately and provide your personal details.\n\nACT NOW — This offer expires in 24 hours!\n\nClick here: http://claim-your-prize-now.com/winner\n\nBest regards,\nPrize Committee`,

        ham: `Hi Team,\n\nJust a quick reminder that our weekly status meeting is scheduled for tomorrow at 10:00 AM in Conference Room B.\n\nPlease come prepared with your project updates and any blockers you'd like to discuss.\n\nThanks,\nSarah`,

        cred: `Hi John,\n\nHere are your new login credentials for the internal portal:\n\nUsername: john.doe@company.com\nPassword: Temp@1234!\nOTP Code: 482917\n\nPlease change your password after your first login. Your account number is 4521-7834-2190.\n\nRegards,\nIT Support`,
    };

    // ── State ────────────────────────────────────────────────────
    let stats = JSON.parse(localStorage.getItem("securemailai_stats") || '{"total":0,"spam":0,"ham":0,"injections":0}');
    let history = JSON.parse(localStorage.getItem("securemailai_history") || "[]");
    let lastClassification = null;
    let lastEmailContext = null;

    // ── DOM References ──────────────────────────────────────────
    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => document.querySelectorAll(sel);

    const els = {
        // Tabs
        tabs:           $$("#tabs .tab"),
        tabIndicator:   $("#tabIndicator"),

        // Classify
        emailInput:     $("#emailInput"),
        charCount:      $("#charCount"),
        clearBtn:       $("#clearBtn"),
        classifyBtn:    $("#classifyBtn"),
        resultCard:     $("#resultCard"),
        verdict:        $("#verdict"),
        verdictIcon:    $("#verdictIcon"),
        verdictLabel:   $("#verdictLabel"),
        verdictConf:    $("#verdictConfidence"),
        hamProb:        $("#hamProb"),
        spamProb:       $("#spamProb"),
        hamBar:         $("#hamBar"),
        spamBar:        $("#spamBar"),
        credWarning:    $("#credWarning"),
        credList:       $("#credList"),
        humanExpl:      $("#humanExplanation"),
        humanExplText:  $("#humanExplanationText"),
        shapBars:       $("#shapBars"),

        // Chat
        chatMessages:   $("#chatMessages"),
        chatInput:      $("#chatInput"),
        chatSendBtn:    $("#chatSendBtn"),
        chatGuard:      $("#chatGuard"),
        llmBadge:       $("#llmBadge"),

        // Dashboard
        statTotalVal:   $("#statTotalValue"),
        statSpamVal:    $("#statSpamValue"),
        statHamVal:     $("#statHamValue"),
        statInjectVal:  $("#statInjectionsValue"),
        historyList:    $("#historyList"),
        clearHistBtn:   $("#clearHistoryBtn"),
        infoLlm:        $("#infoLlm"),

        // System
        systemStatus:   $("#systemStatus"),
    };

    // ── Tabs ────────────────────────────────────────────────────
    function initTabs() {
        els.tabs.forEach(tab => {
            tab.addEventListener("click", () => {
                const target = tab.dataset.tab;
                // panels
                $$(".panel").forEach(p => p.classList.remove("panel--active"));
                $(`#panel-${target}`).classList.add("panel--active");
                // tabs
                els.tabs.forEach(t => t.classList.remove("tab--active"));
                tab.classList.add("tab--active");
                // indicator
                moveIndicator(tab);
            });
        });
        // Initial position
        moveIndicator($(".tab--active"));
        window.addEventListener("resize", () => moveIndicator($(".tab--active")));
    }

    function moveIndicator(tab) {
        const indicator = els.tabIndicator;
        indicator.style.left = tab.offsetLeft + "px";
        indicator.style.width = tab.offsetWidth + "px";
    }

    // ── Health Check ────────────────────────────────────────────
    async function checkHealth() {
        try {
            const res = await fetch(API.health);
            const data = await res.json();
            const dot = els.systemStatus.querySelector(".status-dot");
            const txt = els.systemStatus.querySelector(".status-text");

            dot.className = "status-dot status-dot--online";
            txt.textContent = "All systems operational";

            // LLaMA status
            if (data.models.llama_available) {
                els.infoLlm.textContent = "Ollama — Online ✓";
                els.llmBadge.textContent = "LLaMA — Online";
                els.llmBadge.style.background = "rgba(0,229,160,0.1)";
                els.llmBadge.style.color = "var(--accent-green)";
                els.llmBadge.style.borderColor = "rgba(0,229,160,0.2)";
            } else {
                els.infoLlm.textContent = "Ollama — Offline (fallback mode)";
                els.llmBadge.textContent = "LLaMA — Offline";
                els.llmBadge.style.background = "rgba(245,158,11,0.1)";
                els.llmBadge.style.color = "var(--accent-amber)";
                els.llmBadge.style.borderColor = "rgba(245,158,11,0.2)";
            }
        } catch {
            const dot = els.systemStatus.querySelector(".status-dot");
            const txt = els.systemStatus.querySelector(".status-text");
            dot.className = "status-dot status-dot--error";
            txt.textContent = "Server offline";
            els.infoLlm.textContent = "Unavailable";
        }
    }

    // ── Classify ────────────────────────────────────────────────
    function initClassify() {
        // Character count
        els.emailInput.addEventListener("input", () => {
            els.charCount.textContent = `${els.emailInput.value.length} characters`;
        });

        // Clear
        els.clearBtn.addEventListener("click", () => {
            els.emailInput.value = "";
            els.charCount.textContent = "0 characters";
            els.resultCard.hidden = true;
        });

        // Samples
        $$("#sampleSpam, #sampleHam, #sampleCred").forEach(btn => {
            btn.addEventListener("click", () => {
                const key = btn.dataset.sample;
                els.emailInput.value = SAMPLES[key];
                els.charCount.textContent = `${SAMPLES[key].length} characters`;
            });
        });

        // Classify button
        els.classifyBtn.addEventListener("click", classifyEmail);
    }

    async function classifyEmail() {
        const text = els.emailInput.value.trim();
        if (!text) return;

        // Loading state
        const btnText = els.classifyBtn.querySelector(".btn__text");
        const btnLoader = els.classifyBtn.querySelector(".btn__loader");
        btnText.hidden = true;
        btnLoader.hidden = false;
        els.classifyBtn.disabled = true;

        try {
            const res = await fetch(API.classify, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email_text: text }),
            });
            const data = await res.json();
            renderResult(data);

            // Save context for chat
            lastClassification = data;
            lastEmailContext = text;

            // Update stats
            stats.total++;
            if (data.label === "Spam") stats.spam++;
            else stats.ham++;
            saveStats();
            updateDashboardStats();

            // Add to history
            addToHistory(text, data);
        } catch (err) {
            console.error(err);
        } finally {
            btnText.hidden = false;
            btnLoader.hidden = true;
            els.classifyBtn.disabled = false;
        }
    }

    function renderResult(data) {
        els.resultCard.hidden = false;

        // Verdict
        const isSpam = data.label === "Spam";
        els.verdict.className = `verdict ${isSpam ? "verdict--spam" : "verdict--ham"}`;
        els.verdictIcon.textContent = isSpam ? "🚨" : "✅";
        els.verdictLabel.textContent = data.label;
        els.verdictLabel.style.color = isSpam ? "var(--accent-red)" : "var(--accent-green)";
        els.verdictConf.textContent = `Confidence: ${(data.confidence * 100).toFixed(1)}%`;

        // Probability bars
        const hamPct = (data.ham_probability * 100).toFixed(1);
        const spamPct = (data.spam_probability * 100).toFixed(1);
        els.hamProb.textContent = `${hamPct}%`;
        els.spamProb.textContent = `${spamPct}%`;
        // Animate bars after a frame
        requestAnimationFrame(() => {
            els.hamBar.style.width = `${hamPct}%`;
            els.spamBar.style.width = `${spamPct}%`;
        });

        // Credential warning
        if (data.credential_risks && data.credential_risks.length > 0) {
            els.credWarning.hidden = false;
            els.credList.innerHTML = data.credential_risks
                .map(c => `<li>${c.type}</li>`)
                .join("");
        } else {
            els.credWarning.hidden = true;
        }

        // Human-readable explanation
        if (data.human_explanation) {
            els.humanExpl.hidden = false;
            // Use inline-only markdown (no line breaks / p-wrapping)
            els.humanExplText.innerHTML = data.human_explanation
                .replace(/\*\*(.*?)\*\*/g, '<strong style="color:var(--text-primary)">$1</strong>');
        } else {
            els.humanExpl.hidden = true;
        }

        // SHAP bars
        renderShapBars(data.explanation);

        // Scroll to result
        els.resultCard.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function renderShapBars(explanation) {
        if (!explanation || explanation.length === 0) {
            els.shapBars.innerHTML = '<p style="color:var(--text-muted);font-size:0.85rem;">No significant features detected.</p>';
            return;
        }

        const maxAbs = Math.max(...explanation.map(e => Math.abs(e.contribution)));

        els.shapBars.innerHTML = explanation.map(e => {
            const pct = Math.min((Math.abs(e.contribution) / maxAbs) * 50, 50);
            const isPositive = e.contribution > 0;
            const fillClass = isPositive ? "shap-bar__fill--positive" : "shap-bar__fill--negative";
            const valClass = isPositive ? "shap-bar__value--positive" : "shap-bar__value--negative";

            let fillStyle;
            if (isPositive) {
                fillStyle = `left:50%; width:${pct}%`;
            } else {
                fillStyle = `right:50%; width:${pct}%`;
            }

            return `
                <div class="shap-bar">
                    <span class="shap-bar__word" title="${e.word}">${e.word}</span>
                    <div class="shap-bar__track">
                        <div class="shap-bar__center"></div>
                        <div class="shap-bar__fill ${fillClass}" style="${fillStyle}"></div>
                    </div>
                    <span class="shap-bar__value ${valClass}">
                        ${e.contribution > 0 ? "+" : ""}${e.contribution.toFixed(4)}
                    </span>
                </div>
            `;
        }).join("");
    }

    // ── History ─────────────────────────────────────────────────
    function addToHistory(text, data) {
        const entry = {
            text: text.substring(0, 100),
            label: data.label,
            confidence: data.confidence,
            time: new Date().toISOString(),
        };
        history.unshift(entry);
        if (history.length > 50) history.pop();
        localStorage.setItem("securemailai_history", JSON.stringify(history));
        renderHistory();
    }

    function renderHistory() {
        if (history.length === 0) {
            els.historyList.innerHTML = '<div class="history-empty">No classifications yet. Analyze an email to get started.</div>';
            return;
        }
        els.historyList.innerHTML = history.map(h => {
            const isSpam = h.label === "Spam";
            const icon = isSpam ? "🚨" : "✅";
            const labelClass = isSpam ? "history-item__label--spam" : "history-item__label--ham";
            return `
                <div class="history-item">
                    <span class="history-item__icon">${icon}</span>
                    <span class="history-item__text">${escapeHtml(h.text)}</span>
                    <span class="history-item__label ${labelClass}">${h.label}</span>
                    <span class="history-item__conf">${(h.confidence * 100).toFixed(1)}%</span>
                </div>
            `;
        }).join("");
    }

    // ── Chat ────────────────────────────────────────────────────
    function initChat() {
        els.chatSendBtn.addEventListener("click", sendChat);
        els.chatInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendChat();
            }
        });
        // Auto-resize textarea
        els.chatInput.addEventListener("input", () => {
            els.chatInput.style.height = "auto";
            els.chatInput.style.height = Math.min(els.chatInput.scrollHeight, 120) + "px";
        });
    }

    async function sendChat() {
        const text = els.chatInput.value.trim();
        if (!text) return;

        // Show user message
        appendChatMsg("user", text);
        els.chatInput.value = "";
        els.chatInput.style.height = "auto";

        // Show typing indicator
        const typingEl = appendTyping();

        try {
            const res = await fetch(API.chat, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    prompt: text,
                    email_context: lastEmailContext || "",
                    classification: lastClassification || null,
                }),
            });
            const data = await res.json();

            typingEl.remove();

            if (data.source === "guard") {
                appendChatMsg("system", data.response, "⚠️", "guard");
                stats.injections++;
                saveStats();
                updateDashboardStats();

                // Show guard details
                if (data.guard_result && data.guard_result.explanation) {
                    const details = data.guard_result.explanation
                        .map(e => `<strong>${e.word}</strong> → ${e.contribution > 0 ? "+" : ""}${e.contribution.toFixed(3)} (${e.direction})`)
                        .join("<br>");
                    appendChatMsg("system", `<p><strong>Guard Analysis:</strong></p><p>${details}</p>`, "🔍", "analysis");
                }
            } else {
                const source = data.source === "llama" ? `via ${data.model}` : "fallback mode";
                appendChatMsg("system", formatMarkdown(data.response), "🤖", source);
            }

            // Flash guard badge
            els.chatGuard.hidden = false;
            setTimeout(() => { els.chatGuard.hidden = true; }, 3000);
        } catch (err) {
            typingEl.remove();
            appendChatMsg("system", "Failed to reach the server. Please try again.", "❌");
        }
    }

    function appendChatMsg(role, content, avatar = null, source = null) {
        const msg = document.createElement("div");
        msg.className = `chat-msg chat-msg--${role}`;

        const avatarIcon = avatar || (role === "user" ? "👤" : "🛡️");
        let html = `
            <div class="chat-msg__avatar">${avatarIcon}</div>
            <div class="chat-msg__body">
                ${content.startsWith("<") ? content : `<p>${escapeHtml(content)}</p>`}
                ${source ? `<span class="chat-msg__source">${source}</span>` : ""}
            </div>
        `;
        msg.innerHTML = html;
        els.chatMessages.appendChild(msg);
        els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
        return msg;
    }

    function appendTyping() {
        const msg = document.createElement("div");
        msg.className = "chat-msg chat-msg--system";
        msg.innerHTML = `
            <div class="chat-msg__avatar">🤖</div>
            <div class="chat-msg__body">
                <div class="typing-dots"><span></span><span></span><span></span></div>
            </div>
        `;
        els.chatMessages.appendChild(msg);
        els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
        return msg;
    }

    // ── Dashboard ───────────────────────────────────────────────
    function updateDashboardStats() {
        animateCounter(els.statTotalVal, stats.total);
        animateCounter(els.statSpamVal, stats.spam);
        animateCounter(els.statHamVal, stats.ham);
        animateCounter(els.statInjectVal, stats.injections);
    }

    function animateCounter(el, target) {
        const current = parseInt(el.textContent) || 0;
        if (current === target) return;
        const diff = target - current;
        const steps = 20;
        let step = 0;
        const interval = setInterval(() => {
            step++;
            el.textContent = Math.round(current + (diff * step / steps));
            if (step >= steps) {
                el.textContent = target;
                clearInterval(interval);
            }
        }, 25);
    }

    function saveStats() {
        localStorage.setItem("securemailai_stats", JSON.stringify(stats));
    }

    function initDashboard() {
        updateDashboardStats();
        renderHistory();
        els.clearHistBtn.addEventListener("click", () => {
            history = [];
            stats = { total: 0, spam: 0, ham: 0, injections: 0 };
            localStorage.removeItem("securemailai_history");
            localStorage.removeItem("securemailai_stats");
            renderHistory();
            updateDashboardStats();
        });
    }

    // ── Helpers ──────────────────────────────────────────────────
    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    function formatMarkdown(text) {
        // Simple markdown → HTML
        return text
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            .replace(/\*(.*?)\*/g, "<em>$1</em>")
            .replace(/`(.*?)`/g, '<code style="background:rgba(255,255,255,0.06);padding:1px 5px;border-radius:3px;font-family:var(--font-mono);font-size:0.82em;">$1</code>')
            .replace(/\n/g, "<br>")
            .replace(/^(.+)$/gm, "<p>$1</p>")
            .replace(/<p><br><\/p>/g, "");
    }

    // ── Init ────────────────────────────────────────────────────
    function init() {
        initTabs();
        initClassify();
        initChat();
        initDashboard();
        checkHealth();
        // Re-check health every 30s
        setInterval(checkHealth, 30000);
    }

    document.addEventListener("DOMContentLoaded", init);
})();
