/* Indoor Air Guardian Controller */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("indoorForm");
  const outEl = document.getElementById("indoorResults");

  async function analyzeIndoor() {
    const loc = NirikshanApp.getLocation();
    outEl.innerHTML = '<div class="skeleton" style="height:260px;"></div>';

    try {
      const res = await NirikshanAPI.post("/api/indoor/analyze", {
        latitude: loc.latitude,
        longitude: loc.longitude,
        ventilation: document.getElementById("inVentilation").value,
        cooking_frequency: document.getElementById("inCooking").value,
        window_status: document.getElementById("inWindow").value,
        smoking_exposure: document.getElementById("inSmoking").value,
        dust_conditions: document.getElementById("inDust").value,
        cleaning_frequency: document.getElementById("inCleaning").value,
        filtration_available: document.getElementById("inFiltration").value,
      });
      const d = res.data;
      const r = d.recommendations;

      outEl.innerHTML = `
        <div class="stack-md">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <h2 class="card-title" style="margin:0;">Indoor Advisory: ${NirikshanApp.escapeHtml(d.advisory_level)}</h2>
            <span class="provenance-tag">${NirikshanApp.escapeHtml(d.provenance)}</span>
          </div>
          <div style="font-size:13px; color:var(--text-secondary);">
            Outdoor Reference (${NirikshanApp.escapeHtml(loc.city)}): US AQI ${d.outdoor_context.us_aqi ?? "Unavailable"} &bull; PM2.5 ${d.outdoor_context.pm2_5 !== null ? `${d.outdoor_context.pm2_5} µg/m³` : "Not available"}
          </div>
          <div class="banner banner-info">
            <div><strong>Top Priorities:</strong> ${NirikshanApp.escapeHtml((d.priorities || []).join(" "))}</div>
          </div>
          <div class="grid-2">
            <div class="card" style="padding:14px;"><strong>Ventilation Timing</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.ventilation_timing)}</p></div>
            <div class="card" style="padding:14px;"><strong>Cooking Exhaust</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.cooking_exhaust)}</p></div>
            <div class="card" style="padding:14px;"><strong>Smoke Reduction</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.smoke_reduction)}</p></div>
            <div class="card" style="padding:14px;"><strong>Dust & Cleaning</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.dust_and_cleaning)}</p></div>
            <div class="card" style="padding:14px;"><strong>Filter Maintenance</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.air_filter_maintenance)}</p></div>
            <div class="card" style="padding:14px;"><strong>Window Management</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.window_management)}</p></div>
            <div class="card" style="padding:14px; grid-column: 1 / -1;"><strong>Household Habits & Indoor Plants</strong><p style="margin:6px 0 0 0; font-size:13px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(r.household_habits_and_plants)}</p></div>
          </div>
          <p style="margin:0; font-size:12px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(d.disclaimer)}</p>
        </div>
      `;
    } catch (err) {
      outEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  }

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    analyzeIndoor();
  });
});
