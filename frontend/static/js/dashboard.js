/* Dashboard Page Controller — Clean Executive Overview + 24h Chart.js Graph */
document.addEventListener("DOMContentLoaded", () => {
  const CACHE_KEY = "nirikshan_last_dashboard_v1";
  const errBox = document.getElementById("dashboardErrorBox");
  const aqiSkeleton = document.getElementById("aqiSkeleton");
  const aqiBody = document.getElementById("aqiLoadedBody");
  const refreshBtn = document.getElementById("refreshDashboardBtn");
  const saveFavBtn = document.getElementById("saveFavoriteBtn");
  const savedBar = document.getElementById("savedCitiesBar");
  let overviewChart = null;

  const SHORT_POLLUTANT_NAMES = {
    pm2_5: "Fine particles",
    pm10: "Coarse dust",
    ozone: "Surface ozone",
    nitrogen_dioxide: "Traffic gas",
    sulphur_dioxide: "Sulfur gas",
    carbon_monoxide: "Combustion gas",
  };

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

  function renderOverviewChart(hourly24) {
    const canvas = document.getElementById("overviewTrendChart");
    if (!canvas || typeof Chart === "undefined") return;
    overviewChart?.destroy();

    const rows = Array.isArray(hourly24) ? hourly24 : [];
    const labels = rows.map((h) => (h.time || "").slice(11, 16));

    overviewChart = new Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "US AQI",
            data: rows.map((h) => h.us_aqi),
            borderColor: "#10B981",
            backgroundColor: "rgba(16, 185, 129, 0.14)",
            borderWidth: 2,
            pointRadius: 2,
            tension: 0.35,
            fill: true,
          },
          {
            label: "PM2.5 (µg/m³)",
            data: rows.map((h) => h.pm2_5),
            borderColor: "#22D3EE",
            borderWidth: 2,
            pointRadius: 1.5,
            tension: 0.35,
            fill: false,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "top" } },
        scales: { x: { ticks: { maxTicksLimit: 8 } } },
      },
    });
  }

  function renderPollutantTiles(pollutantCards) {
    const pGrid = document.getElementById("pollutantGrid");
    pGrid.innerHTML = (pollutantCards || [])
      .map(
        (p) => `
        <div class="pollutant-tile">
          <div class="pollutant-tile-label">${NirikshanApp.escapeHtml(p.label)}</div>
          <div class="pollutant-tile-sub">${NirikshanApp.escapeHtml(SHORT_POLLUTANT_NAMES[p.key] || "")}</div>
          <div class="pollutant-tile-val">${NirikshanApp.escapeHtml(p.display_value)}</div>
        </div>`
      )
      .join("");
  }

  function renderWeatherAndScore(weather, scoreObj) {
    const w = weather || {};
    document.getElementById("tempVal").textContent = w.temperature_c !== null && w.temperature_c !== undefined ? `${w.temperature_c} °C` : "N/A";
    document.getElementById("humidityVal").textContent = w.humidity_pct !== null && w.humidity_pct !== undefined ? `${w.humidity_pct}%` : "N/A";
    document.getElementById("windVal").textContent = w.wind_speed_kmh !== null && w.wind_speed_kmh !== undefined ? `${w.wind_speed_kmh} km/h` : "N/A";

    const s = scoreObj || {};
    document.getElementById("cityScoreVal").textContent = s.score !== null && s.score !== undefined ? `${s.score} / 100` : "N/A";
    document.getElementById("cityScoreGrade").textContent = s.grade || "Unavailable";
  }

  function getSlotStatusText(projectedAqi) {
    if (projectedAqi === null) return "Check forecast";
    if (projectedAqi <= 50) return "Favorable outdoors";
    if (projectedAqi <= 100) return "Moderate — pace intensity";
    if (projectedAqi <= 150) return "Shorten strenuous exposure";
    return "Prefer indoor activities";
  }

  function renderGuidanceAndPlan(d, aqiVal) {
    const health = d.health_intelligence || {};
    const exp = d.short_explanation || {};
    const bestWin = (d.forecast_summary?.activity_planner?.recommended_windows || [])[0];
    document.getElementById("insightsBody").innerHTML = `
      <div style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
        <strong>Outdoor Risk Level</strong>
        <span class="badge ${NirikshanApp.getAqiBadgeClass(aqiVal)}">${NirikshanApp.escapeHtml(health.risk_level || "UNKNOWN")}</span>
      </div>
      <p style="margin:0; font-size:13.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(exp.suggested_action || health.level_summary || "")}</p>
      ${
        bestWin
          ? `<div class="overview-summary-strip">
              <strong>Best Lower-AQI Window:</strong> ${NirikshanApp.escapeHtml(bestWin.hour_label)} (US AQI ${bestWin.us_aqi}) &bull; <a href="/assistant">Ask Nirikshan AI</a>
            </div>`
          : `<a href="/assistant" style="font-size:13px;">Ask Nirikshan AI for personalized advice &rarr;</a>`
      }
    `;

    const plan = d.daily_action_plan || {};
    document.getElementById("dailyPlanBody").innerHTML = (plan.slots || [])
      .map((s) => {
        const shortPeriod = s.period.split(" ")[0];
        const statusText = getSlotStatusText(s.projected_us_aqi);
        return `
          <div class="action-slot-row">
            <div>
              <strong>${NirikshanApp.escapeHtml(shortPeriod)}</strong>
              <span style="font-size:12.5px; color:var(--text-secondary); margin-left:8px;">${NirikshanApp.escapeHtml(statusText)}</span>
            </div>
            <span class="badge badge-info">${s.projected_us_aqi !== null ? `US AQI ~${s.projected_us_aqi}` : "N/A"}</span>
          </div>`;
      })
      .join("");
  }

  function renderDashboard(d, isCachedFallback = false) {
    aqiSkeleton?.classList.add("hidden");
    aqiBody?.classList.remove("hidden");

    const nowDate = new Date().toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
    document.getElementById("welcomeSubtext").textContent = `${d.city} • ${nowDate} • US EPA AQI`;

    NirikshanApp.setLastUpdated(d.fetched_at);
    document.getElementById("aqiCoordsLabel").textContent =
      `Lat ${d.coordinates.latitude}, Lon ${d.coordinates.longitude}`;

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
    const gaugeTrack = document.getElementById("aqiGaugeTrack");
    if (gaugeTrack) {
      gaugeTrack.setAttribute("aria-label", `US AQI gauge at ${aqiVal ?? "unavailable"} (${d.aqi_info.category})`);
    }

    const dom = d.dominant_pollutant || {};
    const domVal = dom.value !== null && dom.value !== undefined ? `${dom.value} ${dom.unit}` : "";
    document.getElementById("dominantShortText").textContent =
      `${dom.label || "Unavailable"}${domVal ? ` (${domVal})` : ""}`;

    renderOverviewChart(d.forecast_summary?.hourly_24h || []);
    renderPollutantTiles(d.pollutant_cards);
    renderWeatherAndScore(d.weather, d.city_environmental_score);
    renderGuidanceAndPlan(d, aqiVal);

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

  document.querySelectorAll(".city-preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      NirikshanApp.setLocation({
        city: btn.dataset.city,
        latitude: Number(btn.dataset.lat),
        longitude: Number(btn.dataset.lon),
        source: "preset",
      });
    });
  });

  window.addEventListener("nirikshan:location-changed", loadDashboard);
  loadSavedCities();
  loadDashboard();
});
