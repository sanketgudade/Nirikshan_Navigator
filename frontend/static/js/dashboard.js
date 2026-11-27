/* Dashboard Page Controller */
document.addEventListener("DOMContentLoaded", () => {
  const CACHE_KEY = "nirikshan_last_dashboard_v1";
  const errBox = document.getElementById("dashboardErrorBox");
  const aqiSkeleton = document.getElementById("aqiSkeleton");
  const aqiBody = document.getElementById("aqiLoadedBody");
  const refreshBtn = document.getElementById("refreshDashboardBtn");
  const saveFavBtn = document.getElementById("saveFavoriteBtn");
  const savedBar = document.getElementById("savedCitiesBar");

  async function loadSavedCities() {
    if (!savedBar) return;
    try {
      const res = await NirikshanAPI.get("/api/cities/saved");
      const cities = res.data.cities || [];
      if (!cities.length) {
        savedBar.innerHTML = "";
        return;
      }
      savedBar.innerHTML = cities
        .map(
          (c) => `
          <span class="badge badge-info" style="gap:8px; padding:5px 10px;">
            <button type="button" class="saved-city-switch" data-lat="${c.latitude}" data-lon="${c.longitude}" data-name="${NirikshanApp.escapeHtml(c.name)}" style="background:none;border:none;color:inherit;cursor:pointer;font-weight:600;">
              ${NirikshanApp.escapeHtml(c.name)}
            </button>
            <button type="button" class="saved-city-del" data-id="${c.id}" aria-label="Remove ${NirikshanApp.escapeHtml(c.name)}" style="background:none;border:none;color:inherit;cursor:pointer;">&times;</button>
          </span>`
        )
        .join("");

      savedBar.querySelectorAll(".saved-city-switch").forEach((btn) => {
        btn.addEventListener("click", () => {
          NirikshanApp.setLocation({
            city: btn.dataset.name,
            latitude: Number(btn.dataset.lat),
            longitude: Number(btn.dataset.lon),
            source: "saved",
          });
        });
      });

      savedBar.querySelectorAll(".saved-city-del").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await NirikshanAPI.del(`/api/cities/saved/${btn.dataset.id}`);
          loadSavedCities();
        });
      });
    } catch (_) {
      /* non-fatal */
    }
  }

  function renderDashboard(d, isCachedFallback = false) {
    aqiSkeleton?.classList.add("hidden");
    aqiBody?.classList.remove("hidden");

    const nowDate = new Date().toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "short", day: "numeric" });
    document.getElementById("welcomeSubtext").textContent =
      `Selected City: ${d.city} • ${nowDate} • Standard: US EPA AQI`;

    NirikshanApp.setLastUpdated(d.fetched_at);
    document.getElementById("aqiCoordsLabel").textContent =
      `Coordinates: ${d.coordinates.latitude}, ${d.coordinates.longitude} (${d.timezone || "auto"})`;

    const aqiVal = d.us_aqi;
    const aqiNumEl = document.getElementById("aqiValueNumber");
    aqiNumEl.textContent = aqiVal !== null && aqiVal !== undefined ? String(aqiVal) : "N/A";
    aqiNumEl.style.color = d.aqi_info.color || "var(--text-primary)";

    const catBadge = document.getElementById("aqiCategoryBadge");
    catBadge.textContent = `${d.aqi_info.category} (US AQI)`;
    catBadge.className = `badge ${NirikshanApp.getAqiBadgeClass(aqiVal)}`;

    document.getElementById("aqiInterpretation").textContent = d.aqi_info.interpretation || "";
    const pct = aqiVal !== null ? Math.max(0, Math.min(100, (aqiVal / 300) * 100)) : 0;
    document.getElementById("aqiGaugeMarker").style.left = `${pct}%`;

    const exp = d.short_explanation || {};
    document.getElementById("aqiShortExplanation").textContent =
      exp.direct_answer || d.aqi_info.interpretation || "";

    // Weather & City Environmental Score
    const w = d.weather || {};
    document.getElementById("tempVal").textContent = w.temperature_c !== null && w.temperature_c !== undefined ? `${w.temperature_c} °C` : "Not available";
    document.getElementById("humidityVal").textContent = w.humidity_pct !== null && w.humidity_pct !== undefined ? `${w.humidity_pct}%` : "Not available";
    document.getElementById("windVal").textContent = w.wind_speed_kmh !== null && w.wind_speed_kmh !== undefined ? `${w.wind_speed_kmh} km/h` : "Not available";

    const scoreObj = d.city_environmental_score || {};
    document.getElementById("cityScoreVal").textContent = scoreObj.score !== null && scoreObj.score !== undefined ? `${scoreObj.score} / 100` : "Not available";
    document.getElementById("cityScoreGrade").textContent = scoreObj.grade || "Unavailable";
    document.getElementById("cityScoreDisclaimer").textContent = scoreObj.disclaimer || "";

    // Pollutant Cards
    const pGrid = document.getElementById("pollutantGrid");
    pGrid.innerHTML = (d.pollutant_cards || [])
      .map(
        (p) => `
        <article class="card pollutant-card">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${NirikshanApp.escapeHtml(p.label)}</strong>
            <span class="provenance-tag">${NirikshanApp.escapeHtml(p.provenance)}</span>
          </div>
          <div style="font-size:12px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(p.full_name)}</div>
          <div class="pollutant-val">${NirikshanApp.escapeHtml(p.display_value)}</div>
          <p style="margin:0; font-size:12.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(p.summary)}</p>
        </article>`
      )
      .join("");

    // Insights & Dominant Pollutant
    const dom = d.dominant_pollutant || {};
    const health = d.health_intelligence || {};
    const bestWin = (d.forecast_summary?.activity_planner?.recommended_windows || [])[0];
    document.getElementById("insightsBody").innerHTML = `
      <div class="banner banner-info">
        <div>
          <strong>Dominant Pollutant: ${NirikshanApp.escapeHtml(dom.label || "Unavailable")}</strong>
          <div style="font-size:13px; margin-top:4px;">${NirikshanApp.escapeHtml(dom.explanation || "")}</div>
        </div>
      </div>
      <div>
        <strong>Risk Level: <span class="badge ${NirikshanApp.getAqiBadgeClass(aqiVal)}">${NirikshanApp.escapeHtml(health.risk_level || "UNKNOWN")}</span></strong>
        <p style="margin:6px 0 0 0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(health.level_summary || "")}</p>
      </div>
      ${
        bestWin
          ? `<div class="banner banner-info">
              <span><strong>Suggested Lower-AQI Window:</strong> Around ${NirikshanApp.escapeHtml(bestWin.hour_label)} (Forecast US AQI: ${bestWin.us_aqi}). ${NirikshanApp.escapeHtml(bestWin.suitability)}</span>
            </div>`
          : ""
      }
    `;

    // Daily Air Action Plan
    const plan = d.daily_action_plan || {};
    document.getElementById("dailyPlanBody").innerHTML = (plan.slots || [])
      .map(
        (s) => `
        <div style="padding:12px; border-radius:10px; border:1px solid var(--border-subtle); background:rgba(148,163,184,0.06);">
          <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <strong>${NirikshanApp.escapeHtml(s.period)}</strong>
            <span class="badge badge-info">${s.projected_us_aqi !== null ? `US AQI ~${s.projected_us_aqi}` : "No forecast"}</span>
          </div>
          <div style="font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(s.action)}</div>
        </div>`
      )
      .join("");

    // Triggered alerts toast/banner
    if (!isCachedFallback && Array.isArray(d.triggered_alerts) && d.triggered_alerts.length) {
      const first = d.triggered_alerts[0];
      NirikshanApp.showToast(`Alert triggered: ${first.city} ${first.metric} reached ${first.current_value} (threshold ${first.threshold})`);
    }
  }

  async function loadDashboard() {
    const loc = NirikshanApp.getLocation();
    errBox?.classList.add("hidden");
    aqiSkeleton?.classList.remove("hidden");
    aqiBody?.classList.add("hidden");

    try {
      const url = `/api/dashboard?latitude=${loc.latitude}&longitude=${loc.longitude}&city=${encodeURIComponent(loc.city)}`;
      const res = await NirikshanAPI.get(url);
      localStorage.setItem(CACHE_KEY, JSON.stringify({ data: res.data, cachedAt: new Date().toISOString() }));
      renderDashboard(res.data, false);
    } catch (err) {
      aqiSkeleton?.classList.add("hidden");
      let cached = null;
      try {
        cached = JSON.parse(localStorage.getItem(CACHE_KEY) || "null");
      } catch (_) {
        cached = null;
      }

      if (cached && cached.data) {
        const hhmm = new Date(cached.cachedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        errBox.innerHTML = `
          <div class="banner banner-warning">
            <span>Environmental data unavailable (${NirikshanApp.escapeHtml(err.message)}) — showing last cached value from ${NirikshanApp.escapeHtml(hhmm)}.</span>
            <button id="retryDashBtn" class="btn btn-secondary" type="button">Retry</button>
          </div>`;
        errBox.classList.remove("hidden");
        renderDashboard(cached.data, true);
      } else {
        errBox.innerHTML = `
          <div class="banner banner-error">
            <span>No environmental data available: ${NirikshanApp.escapeHtml(err.message)}</span>
            <button id="retryDashBtn" class="btn btn-secondary" type="button">Retry</button>
          </div>`;
        errBox.classList.remove("hidden");
      }
      document.getElementById("retryDashBtn")?.addEventListener("click", loadDashboard);
    }
  }

  refreshBtn?.addEventListener("click", loadDashboard);
  saveFavBtn?.addEventListener("click", async () => {
    const loc = NirikshanApp.getLocation();
    try {
      await NirikshanAPI.post("/api/cities/saved", {
        name: loc.city,
        latitude: loc.latitude,
        longitude: loc.longitude,
      });
      NirikshanApp.showToast(`Saved ${loc.city} to favorites.`);
      loadSavedCities();
    } catch (err) {
      NirikshanApp.showToast(err.message);
    }
  });

  window.addEventListener("nirikshan:location-changed", loadDashboard);
  loadSavedCities();
  loadDashboard();
});
