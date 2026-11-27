/* Health Intelligence, Outdoor Planner, Personal Exposure & Pollution Awareness Controller */
document.addEventListener("DOMContentLoaded", () => {
  const tabBtns = Array.from(document.querySelectorAll(".tab-btn"));
  const tabIds = ["tab-health", "tab-exposure", "tab-awareness"];

  function activateTab(btn) {
    const target = btn.dataset.tab;
    tabBtns.forEach((b) => {
      const selected = b === btn;
      b.classList.toggle("active", selected);
      b.setAttribute("aria-selected", selected ? "true" : "false");
      b.setAttribute("tabindex", selected ? "0" : "-1");
    });
    tabIds.forEach((id) => {
      document.getElementById(id)?.classList.toggle("hidden", id !== target);
    });
  }

  tabBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => activateTab(btn));
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        const next = tabBtns[(idx + 1) % tabBtns.length];
        activateTab(next);
        next.focus();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        const prev = tabBtns[(idx - 1 + tabBtns.length) % tabBtns.length];
        activateTab(prev);
        prev.focus();
      }
    });
  });

  // 1. Health Advisory & Smart Outdoor Activity Planner
  const healthForm = document.getElementById("healthForm");
  const healthOut = document.getElementById("healthResultsArea");
  const plannerOut = document.getElementById("activityPlannerArea");

  async function runHealthAnalysis() {
    const loc = NirikshanApp.getLocation();
    const category = document.getElementById("healthCategorySelect").value;
    const activity = document.getElementById("plannerActivitySelect").value;

    healthOut.innerHTML = '<div class="card skeleton" style="height:180px;"></div><div class="card skeleton" style="height:180px;"></div>';
    plannerOut.innerHTML = '<div class="skeleton" style="height:140px;"></div>';

    try {
      const res = await NirikshanAPI.post("/api/health/analyze", {
        city: loc.city,
        latitude: loc.latitude,
        longitude: loc.longitude,
        health_category: category,
        activity,
      });
      const { health, daily_action_plan, activity_planner } = res.data;

      healthOut.innerHTML = `
        <article class="card stack-md">
          <div class="card-header" style="margin-bottom:0;">
            <div>
              <h2 class="card-title">Personalized Risk: ${NirikshanApp.escapeHtml(health.category_label)}</h2>
              <p class="card-subtitle">${NirikshanApp.escapeHtml(res.data.city)} • US AQI: ${health.us_aqi ?? "Unavailable"}</p>
            </div>
            <span class="badge ${NirikshanApp.getAqiBadgeClass(health.us_aqi)}">${NirikshanApp.escapeHtml(health.risk_level)}</span>
          </div>
          <p style="margin:0; font-weight:600;">${NirikshanApp.escapeHtml(health.level_summary)}</p>
          <p style="margin:0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(health.personalized_guidance || "")}</p>
          <div>
            <strong>Exercise Guidance:</strong>
            <p style="margin:4px 0 0 0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(health.exercise_recommendation)}</p>
          </div>
          <div>
            <strong>Precautions & Protective Actions:</strong>
            <ul style="margin:6px 0 0 18px; padding:0; font-size:13.5px;">
              ${(health.general_precautions || []).map((x) => `<li>${NirikshanApp.escapeHtml(x)}</li>`).join("")}
              ${(health.protective_actions || []).map((x) => `<li>${NirikshanApp.escapeHtml(x)}</li>`).join("")}
            </ul>
          </div>
          <span class="provenance-tag">${NirikshanApp.escapeHtml(health.disclaimer)}</span>
        </article>

        <article class="card stack-md">
          <h2 class="card-title">Daily Air Action Plan</h2>
          ${(daily_action_plan.slots || [])
            .map(
              (s) => `
            <div style="padding:10px 12px; border-radius:8px; border:1px solid var(--border-subtle);">
              <div style="display:flex; justify-content:space-between;">
                <strong>${NirikshanApp.escapeHtml(s.period)}</strong>
                <span class="badge badge-info">${s.projected_us_aqi !== null ? `US AQI ~${s.projected_us_aqi}` : "No data"}</span>
              </div>
              <div style="font-size:13px; color:var(--text-secondary); margin-top:4px;">${NirikshanApp.escapeHtml(s.action)}</div>
            </div>`
            )
            .join("")}
        </article>
      `;

      const wins = activity_planner.recommended_windows || [];
      plannerOut.innerHTML = `
        <div class="card-header">
          <div>
            <h2 class="card-title">Smart Outdoor Activity Planner — ${NirikshanApp.escapeHtml(activity_planner.activity_label)}</h2>
            <p class="card-subtitle">${NirikshanApp.escapeHtml(activity_planner.disclaimer)}</p>
          </div>
          <span class="provenance-tag">Forecast (Open-Meteo)</span>
        </div>
        ${
          wins.length
            ? `<div class="grid-2">${wins
                .map(
                  (w) => `
              <div style="padding:12px; border:1px solid var(--border-subtle); border-radius:10px;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                  <strong>Window: ${NirikshanApp.escapeHtml(w.hour_label)}</strong>
                  <span class="badge ${NirikshanApp.getAqiBadgeClass(w.us_aqi)}">US AQI ${w.us_aqi}</span>
                </div>
                <div style="font-size:13px; margin-top:4px; font-weight:600;">${NirikshanApp.escapeHtml(w.suitability)}</div>
                <div style="font-size:12.5px; color:var(--text-secondary); margin-top:3px;">${NirikshanApp.escapeHtml(w.reason)}</div>
              </div>`
                )
                .join("")}</div>`
            : '<div class="empty-state">Hourly forecast windows unavailable for this location.</div>'
        }
      `;
    } catch (err) {
      healthOut.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
      plannerOut.innerHTML = "";
    }
  }

  healthForm?.addEventListener("submit", (e) => {
    e.preventDefault();
    runHealthAnalysis();
  });

  // 2. Personal Exposure Intelligence
  const expForm = document.getElementById("exposureForm");
  const expOut = document.getElementById("exposureOutput");

  expForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const loc = NirikshanApp.getLocation();
    const overrideVal = document.getElementById("expPm25Override").value.trim();
    const payload = {
      city: loc.city,
      latitude: loc.latitude,
      longitude: loc.longitude,
      activity_type: document.getElementById("expActivity").value,
      duration_hours: parseFloat(document.getElementById("expDuration").value),
    };
    if (overrideVal !== "") payload.pm2_5 = parseFloat(overrideVal);

    expOut.innerHTML = '<div class="skeleton" style="height:180px;"></div>';
    try {
      const res = await NirikshanAPI.post("/api/exposure/analyze", payload);
      const d = res.data;
      expOut.innerHTML = `
        <div class="stack-md">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <h2 class="card-title" style="margin:0;">Estimated Exposure Indicator</h2>
            <span class="provenance-tag">${NirikshanApp.escapeHtml(d.provenance)}</span>
          </div>
          <div style="font-size:32px; font-weight:800; color:var(--accent-secondary);">
            ${d.exposure_indicator} <span style="font-size:14px; font-weight:500;">${NirikshanApp.escapeHtml(d.exposure_unit)}</span>
          </div>
          <div style="font-size:13.5px;">
            PM2.5 used: <strong>${d.pm2_5_ug_m3} µg/m³</strong> &times; <strong>${d.duration_hours} h</strong> | Tier: <strong>${NirikshanApp.escapeHtml(d.relative_tier)}</strong>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Schedule Comparison</th><th>Duration</th><th>Indicator</th></tr></thead>
              <tbody>
                ${(d.schedule_comparisons || [])
                  .map(
                    (s) => `<tr><td>${NirikshanApp.escapeHtml(s.label)}</td><td>${s.duration_hours} h</td><td>${s.exposure_indicator} ${NirikshanApp.escapeHtml(d.exposure_unit)}</td></tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
          <ul style="margin:0 0 0 18px; padding:0; font-size:13px; color:var(--text-secondary);">
            ${(d.reduction_strategies || []).map((st) => `<li>${NirikshanApp.escapeHtml(st)}</li>`).join("")}
          </ul>
        </div>
      `;
    } catch (err) {
      expOut.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  });

  // 3. Pollution Awareness Mode Cards
  const awarenessGrid = document.getElementById("awarenessCardsGrid");
  const awarenessData = [
    { title: "PM2.5 (Fine Particles ≤2.5 µm)", body: "Can penetrate deep into airways. Sources: vehicle exhaust, combustion, secondary haze.", tip: "Check hourly US AQI and avoid congested roads during peaks." },
    { title: "PM10 (Coarse Particles ≤10 µm)", body: "Inhalable dust, pollen, and road particles.", tip: "Use damp mopping indoors and avoid windy dusty sites." },
    { title: "Ground-Level Ozone (O₃)", body: "Forms in sunlight from NOx + VOCs; often peaks in warm afternoons.", tip: "Schedule vigorous exercise early morning or later evening." },
    { title: "Nitrogen Dioxide (NO₂)", body: "Traffic-related gas common along busy urban corridors.", tip: "Choose side streets or parks away from heavy diesel traffic." },
    { title: "Sulphur Dioxide (SO₂)", body: "Gas linked to sulfur-containing industrial and power fuel combustion.", tip: "Limit outdoor exertion downwind of industrial plumes." },
    { title: "Carbon Monoxide (CO)", body: "Colorless combustion gas from idling vehicles and unvented indoor burning.", tip: "Never idle vehicles in enclosed spaces; keep kitchens vented." },
  ];
  if (awarenessGrid) {
    awarenessGrid.innerHTML = awarenessData
      .map(
        (c) => `
      <article class="card stack-md">
        <h3 class="card-title">${NirikshanApp.escapeHtml(c.title)}</h3>
        <p style="margin:0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(c.body)}</p>
        <div class="banner banner-info" style="padding:8px 10px; font-size:12.5px;"><span><strong>Precaution:</strong> ${NirikshanApp.escapeHtml(c.tip)}</span></div>
      </article>`
      )
      .join("");
  }

  window.addEventListener("nirikshan:location-changed", runHealthAnalysis);
  runHealthAnalysis();
});
