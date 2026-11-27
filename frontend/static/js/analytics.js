/* Pollution Forecast & Trend Analytics Controller (Chart.js) */
document.addEventListener("DOMContentLoaded", () => {
  const errBox = document.getElementById("analyticsErrorBox");
  const refreshBtn = document.getElementById("refreshAnalyticsBtn");
  let chartHourly = null;
  let chartPollutants = null;
  let chartWeather = null;

  function destroyCharts() {
    [chartHourly, chartPollutants, chartWeather].forEach((c) => c?.destroy());
  }

  async function loadAnalytics() {
    const loc = NirikshanApp.getLocation();
    errBox?.classList.add("hidden");

    try {
      const [fcRes, histRes] = await Promise.all([
        NirikshanAPI.get(`/api/forecast?latitude=${loc.latitude}&longitude=${loc.longitude}&city=${encodeURIComponent(loc.city)}`),
        NirikshanAPI.get(`/api/analytics/history?latitude=${loc.latitude}&longitude=${loc.longitude}&city=${encodeURIComponent(loc.city)}&days=7`),
      ]);

      const fc = fcRes.data;
      const hist = histRes.data;
      const hourly = fc.hourly_24h || [];
      const labels = hourly.map((h) => (h.time || "").slice(11, 16));

      document.getElementById("weatherCorrelationNote").textContent = fc.weather_relationship?.summary || "";

      if (typeof Chart !== "undefined") {
        destroyCharts();

        chartHourly = new Chart(document.getElementById("hourlyForecastChart"), {
          type: "line",
          data: {
            labels,
            datasets: [
              { label: "US AQI", data: hourly.map((h) => h.us_aqi), borderColor: "#10B981", backgroundColor: "rgba(16,185,129,0.15)", tension: 0.3, fill: true },
              { label: "PM2.5 (µg/m³)", data: hourly.map((h) => h.pm2_5), borderColor: "#22D3EE", tension: 0.3 },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false },
        });

        const first = hourly[0] || {};
        const avg = (key) => {
          const vals = hourly.map((h) => h[key]).filter((v) => v !== null && v !== undefined);
          return vals.length ? Number((vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1)) : 0;
        };

        chartPollutants = new Chart(document.getElementById("pollutantComparisonChart"), {
          type: "bar",
          data: {
            labels: ["PM2.5", "PM10", "O₃", "NO₂"],
            datasets: [
              { label: "Nearest Hour (µg/m³)", data: [first.pm2_5 ?? 0, first.pm10 ?? 0, first.ozone ?? 0, first.nitrogen_dioxide ?? 0], backgroundColor: "#22D3EE" },
              { label: "24h Forecast Mean (µg/m³)", data: [avg("pm2_5"), avg("pm10"), avg("ozone"), avg("nitrogen_dioxide")], backgroundColor: "#10B981" },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false },
        });

        chartWeather = new Chart(document.getElementById("weatherTrendChart"), {
          type: "line",
          data: {
            labels,
            datasets: [
              { label: "Temperature (°C)", data: hourly.map((h) => h.temperature_c), borderColor: "#F59E0B", tension: 0.3 },
              { label: "Wind Speed (km/h)", data: hourly.map((h) => h.wind_speed_kmh), borderColor: "#22D3EE", tension: 0.3 },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false },
        });
      }

      // Spike Detector & Peak Period
      const sp = fc.spike_detector || {};
      const peak = fc.peak_period;
      document.getElementById("spikeDetectorPanel").innerHTML = `
        ${peak ? `<div class="banner banner-warning"><span><strong>24h Peak Period:</strong> ${NirikshanApp.escapeHtml(peak.note)}</span></div>` : ""}
        <div>
          <strong>Detected Forecast Spikes: ${sp.spikes_detected ?? 0}</strong>
          <p style="margin:4px 0; font-size:12.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(sp.method || "")}</p>
        </div>
        ${
          (sp.events || []).length
            ? `<ul style="margin:0 0 0 18px; padding:0; font-size:13px;">${sp.events.map((ev) => `<li><strong>${NirikshanApp.escapeHtml(ev.type)}:</strong> ${NirikshanApp.escapeHtml(ev.detail)}</li>`).join("")}</ul>`
            : '<div class="banner banner-info"><span>No sharp forecast spikes (>=25 US AQI step jump or >1.5 SD outlier) detected in the next 24h.</span></div>'
        }
        <p style="margin:0; font-size:12px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(sp.disclaimer || "")}</p>
      `;

      // Daily Outlook Table
      const daily = fc.daily_outlook || [];
      document.getElementById("dailyOutlookTable").innerHTML = daily.length
        ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Date</th><th>Avg US AQI</th><th>Max US AQI</th><th>Avg PM2.5</th><th>Avg Temp</th></tr></thead><tbody>
          ${daily
            .map(
              (d) => `<tr><td>${NirikshanApp.escapeHtml(d.date)}</td><td>${d.avg_us_aqi ?? "N/A"}</td><td>${d.max_us_aqi ?? "N/A"}</td><td>${d.avg_pm2_5 !== null ? `${d.avg_pm2_5} µg/m³` : "Not available"}</td><td>${d.avg_temp_c !== null ? `${d.avg_temp_c} °C` : "Not available"}</td></tr>`
            )
            .join("")}</tbody></table></div>`
        : '<div class="empty-state">No multi-day forecast data available.</div>';

      // Historical SQLite Snapshots
      const snaps = hist.snapshots || [];
      document.getElementById("historySnapshotsPanel").innerHTML = snaps.length
        ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Fetched At (UTC)</th><th>US AQI</th><th>PM2.5</th><th>PM10</th></tr></thead><tbody>
          ${snaps
            .slice(-8)
            .reverse()
            .map(
              (s) => `<tr><td>${NirikshanApp.escapeHtml(s.fetched_at)}</td><td>${s.us_aqi ?? "N/A"}</td><td>${s.pm2_5 !== null ? `${s.pm2_5} µg/m³` : "Not available"}</td><td>${s.pm10 !== null ? `${s.pm10} µg/m³` : "Not available"}</td></tr>`
            )
            .join("")}</tbody></table></div>`
        : '<div class="empty-state">No historical snapshots stored yet for this coordinate. Visit Overview to record live Open-Meteo snapshots over time.</div>';
    } catch (err) {
      errBox.innerHTML = `<div class="banner banner-error"><span>${NirikshanApp.escapeHtml(err.message)}</span><button id="retryAnalyticsBtn" class="btn btn-secondary" type="button">Retry</button></div>`;
      errBox.classList.remove("hidden");
      document.getElementById("retryAnalyticsBtn")?.addEventListener("click", loadAnalytics);
    }
  }

  refreshBtn?.addEventListener("click", loadAnalytics);
  window.addEventListener("nirikshan:location-changed", loadAnalytics);
  loadAnalytics();
});
