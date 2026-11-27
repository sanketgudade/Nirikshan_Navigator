/* EcoImpact Tracker & Eco-Challenges Controller */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("ecoForm");
  const statsGrid = document.getElementById("ecoStatsGrid");
  const challengesEl = document.getElementById("ecoChallengesList");
  const historyEl = document.getElementById("ecoHistoryList");
  const calcBanner = document.getElementById("ecoCalcBanner");
  let ecoChart = null;

  function renderSummary(data) {
    const s = data.summary || {};
    statsGrid.innerHTML = `
      <div class="card"><div class="card-subtitle">Estimated CO₂ Avoided (Total)</div><div style="font-size:26px; font-weight:800; color:var(--accent-primary);">${s.total_co2_saved_kg ?? 0} kg</div></div>
      <div class="card"><div class="card-subtitle">Weekly CO₂ Avoided</div><div style="font-size:26px; font-weight:800;">${s.weekly_co2_saved_kg ?? 0} kg</div></div>
      <div class="card"><div class="card-subtitle">Weekly Sustainability Score</div><div style="font-size:26px; font-weight:800; color:var(--accent-secondary);">${s.weekly_sustainability_score ?? 0} / 100</div></div>
      <div class="card"><div class="card-subtitle">Challenges Completed</div><div style="font-size:26px; font-weight:800;">${s.completed_challenges ?? 0} / ${s.total_challenges ?? 0}</div></div>
    `;

    const recent = data.recent_activities || [];
    historyEl.innerHTML = recent.length
      ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Mode</th><th>Distance</th><th>Est. CO₂ Saved</th><th>Notes</th></tr></thead><tbody>
        ${recent
          .map(
            (a) => `<tr><td>${NirikshanApp.escapeHtml(a.activity_type)}</td><td>${a.distance_km} km</td><td>${a.co2_saved_g} g</td><td>${NirikshanApp.escapeHtml(a.notes || "—")}</td></tr>`
          )
          .join("")}</tbody></table></div>`
      : '<div class="empty-state">No eco-actions logged yet. Record your first sustainable trip!</div>';

    if (typeof Chart !== "undefined") {
      ecoChart?.destroy();
      const byMode = s.by_mode_g || {};
      const keys = Object.keys(byMode);
      ecoChart = new Chart(document.getElementById("ecoBreakdownChart"), {
        type: "doughnut",
        data: {
          labels: keys.length ? keys : ["No actions logged"],
          datasets: [
            {
              data: keys.length ? keys.map((k) => byMode[k]) : [1],
              backgroundColor: keys.length ? ["#10B981", "#22D3EE", "#F59E0B", "#A855F7", "#3B82F6"] : ["#334155"],
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      });
    }
  }

  function renderChallenges(challenges) {
    challengesEl.innerHTML = (challenges || [])
      .map(
        (c) => `
      <div class="banner ${c.completed ? "badge-good" : "banner-info"}" style="border-radius:10px;">
        <div>
          <strong>${NirikshanApp.escapeHtml(c.title)}</strong>
          <div style="font-size:12.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(c.description || "")}</div>
          <div style="font-size:11.5px; color:var(--text-secondary); margin-top:3px;">${NirikshanApp.escapeHtml(c.estimated_impact || "")}</div>
        </div>
        <button type="button" class="btn ${c.completed ? "btn-secondary" : "btn-primary"} chal-toggle" data-code="${NirikshanApp.escapeHtml(c.code)}">
          ${c.completed ? "Completed" : "Mark Done"}
        </button>
      </div>`
      )
      .join("");

    challengesEl.querySelectorAll(".chal-toggle").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await NirikshanAPI.post(`/api/sustainability/challenges/${encodeURIComponent(btn.dataset.code)}/toggle`, {});
        loadAll();
      });
    });
  }

  async function loadAll() {
    try {
      const res = await NirikshanAPI.get("/api/sustainability/summary");
      renderSummary(res.data);
      renderChallenges(res.data.challenges);
    } catch (err) {
      NirikshanApp.showToast(err.message);
    }
  }

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await NirikshanAPI.post("/api/sustainability/calculate", {
        activity_type: document.getElementById("ecoActivityType").value,
        distance_km: parseFloat(document.getElementById("ecoDistance").value),
        notes: document.getElementById("ecoNotes").value.trim(),
        save: true,
      });
      const calc = res.data.calculation;
      calcBanner.innerHTML = `<div class="banner banner-info"><span>Estimated <strong>${calc.co2_saved_g} g</strong> (${calc.co2_saved_kg} kg) CO₂ avoided using ${NirikshanApp.escapeHtml(calc.formula)}.</span></div>`;
      document.getElementById("ecoNotes").value = "";
      loadAll();
    } catch (err) {
      calcBanner.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  });

  loadAll();
});
