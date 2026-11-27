/* Nirikshan AI Assistant Page Controller */
document.addEventListener("DOMContentLoaded", () => {
  const messagesEl = document.getElementById("chatMessages");
  const explainPanel = document.getElementById("explainablePanel");
  const typingEl = document.getElementById("typingIndicator");
  const form = document.getElementById("chatForm");
  const input = document.getElementById("chatInput");
  const clearBtn = document.getElementById("clearChatBtn");

  function renderExplainable(meta) {
    if (!meta) return;
    const dataUsed = (meta.data_used || []).map((d) => `<li>${NirikshanApp.escapeHtml(d)}</li>`).join("");
    const limits = (meta.limitations || []).map((l) => `<li>${NirikshanApp.escapeHtml(l)}</li>`).join("");

    explainPanel.innerHTML = `
      <div>
        <span class="badge badge-info">${NirikshanApp.escapeHtml(meta.assistant_mode || "Nirikshan AI")}</span>
      </div>
      <div>
        <strong>Confidence:</strong>
        <span style="text-transform:capitalize;">${NirikshanApp.escapeHtml(meta.confidence || "moderate")}</span>
        <p style="margin:4px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(meta.confidence_reason || "")}</p>
      </div>
      <div>
        <strong>Main Reasoning:</strong>
        <p style="margin:4px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(meta.reasoning || "")}</p>
      </div>
      <div>
        <strong>Data Used:</strong>
        <ul style="margin:4px 0 0 18px; padding:0; font-size:13px; color:var(--text-secondary);">${dataUsed || "<li>Live location context</li>"}</ul>
      </div>
      <div>
        <strong>Important Limitations:</strong>
        <ul style="margin:4px 0 0 18px; padding:0; font-size:12.5px; color:var(--text-secondary);">${limits}</ul>
      </div>
    `;
  }

  function appendBubble(role, text, meta = null) {
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role}`;

    if (role === "user") {
      bubble.textContent = text;
    } else {
      const recs = (meta?.recommendations || [])
        .map((r) => `<li>${NirikshanApp.escapeHtml(r)}</li>`)
        .join("");

      bubble.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
          <strong style="color:var(--accent-primary);">Nirikshan AI</strong>
          <button type="button" class="btn btn-secondary copy-resp-btn" style="padding:3px 8px; font-size:11.5px;">Copy</button>
        </div>
        <p style="margin:0 0 8px 0; font-weight:600;">${NirikshanApp.escapeHtml(meta?.direct_answer || text)}</p>
        ${meta?.summary ? `<p style="margin:0 0 8px 0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(meta.summary)}</p>` : ""}
        ${meta?.pollutant_explanation ? `<p style="margin:0 0 8px 0; font-size:13.5px;"><strong>Pollutant Context:</strong> ${NirikshanApp.escapeHtml(meta.pollutant_explanation)}</p>` : ""}
        ${recs ? `<ul style="margin:0 0 8px 18px; padding:0; font-size:13.5px;">${recs}</ul>` : ""}
        ${meta?.best_activity_window ? `<div class="banner banner-info" style="padding:8px 10px; font-size:12.5px;"><span><strong>Timing:</strong> ${NirikshanApp.escapeHtml(meta.best_activity_window)}</span></div>` : ""}
      `;

      bubble.querySelector(".copy-resp-btn")?.addEventListener("click", () => {
        navigator.clipboard?.writeText(meta?.direct_answer || text);
        NirikshanApp.showToast("Response copied.");
      });
    }

    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function loadHistory() {
    try {
      const res = await NirikshanAPI.get("/api/assistant/history");
      const msgs = res.data.messages || [];
      messagesEl.innerHTML = "";
      if (!msgs.length) {
        messagesEl.innerHTML =
          '<div class="empty-state">Ask Nirikshan AI about outdoor exercise, dominant pollutants, indoor air tips, or commuting choices for your selected city.</div>';
        return;
      }
      msgs.forEach((m) => appendBubble(m.role, m.content, m.metadata));
      const lastAst = [...msgs].reverse().find((m) => m.role === "assistant" && m.metadata);
      if (lastAst) renderExplainable(lastAst.metadata);
    } catch (_) {
      /* ignore */
    }
  }

  async function sendQuestion(questionText) {
    const empty = messagesEl.querySelector(".empty-state");
    if (empty) empty.remove();

    appendBubble("user", questionText);
    typingEl.classList.remove("hidden");
    const loc = NirikshanApp.getLocation();

    try {
      const res = await NirikshanAPI.post("/api/assistant/chat", {
        message: questionText,
        city: loc.city,
        latitude: loc.latitude,
        longitude: loc.longitude,
        activity_type: document.getElementById("chatActivityType").value,
        health_category: document.getElementById("chatHealthCategory").value,
      });
      appendBubble("assistant", res.data.direct_answer, res.data);
      renderExplainable(res.data);
    } catch (err) {
      appendBubble("assistant", `Error: ${err.message}`, {
        direct_answer: `Unable to process request: ${err.message}`,
      });
    } finally {
      typingEl.classList.add("hidden");
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    sendQuestion(q);
  });

  document.querySelectorAll(".prompt-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      sendQuestion(chip.textContent.trim());
    });
  });

  clearBtn.addEventListener("click", async () => {
    await NirikshanAPI.del("/api/assistant/history");
    messagesEl.innerHTML = '<div class="empty-state">Conversation cleared. Ask a new question below.</div>';
    explainPanel.innerHTML = '<div class="empty-state">Ask a question to inspect the structured reasoning behind the response.</div>';
    NirikshanApp.showToast("Conversation history cleared.");
  });

  loadHistory();
});
