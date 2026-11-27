/* Settings & System Status Controller */
document.addEventListener("DOMContentLoaded", async () => {
  const form = document.getElementById("settingsForm");
  const statusEl = document.getElementById("systemStatusPanel");

  try {
    const [prefsRes, healthRes] = await Promise.all([
      NirikshanAPI.get("/api/preferences"),
      NirikshanAPI.get("/api/health"),
    ]);
    const p = prefsRes.data;
    const h = healthRes.data;
    document.getElementById("setTheme").value = p.theme || "dark";
    document.getElementById("setHealthCategory").value = p.health_category || "general_adult";
    document.getElementById("setDefaultCity").value = p.default_city || "Pune";

    statusEl.innerHTML = `
      <div class="banner banner-info"><span>Backend Status: <strong>${NirikshanApp.escapeHtml(h.status)}</strong> (v${NirikshanApp.escapeHtml(h.version)})</span></div>
      <div class="banner banner-info"><span>Database: <strong>${h.database_ok ? "SQLite Connected" : "Unavailable"}</strong></span></div>
      <div class="banner banner-info"><span>AI Engine: <strong>${h.gemini_configured ? "Google Gemini Configured + Fallback Ready" : "Deterministic Fallback Active (No Gemini Key Set)"}</strong></span></div>
      <div class="banner banner-info"><span>AQI Standard: <strong>US EPA AQI</strong> (CPCB India AQI not provided by Open-Meteo)</span></div>
    `;
  } catch (err) {
    statusEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
  }

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const loc = NirikshanApp.getLocation();
    const theme = document.getElementById("setTheme").value;
    try {
      await NirikshanAPI.post("/api/preferences", {
        theme,
        health_category: document.getElementById("setHealthCategory").value,
        default_city: document.getElementById("setDefaultCity").value.trim(),
        default_lat: loc.latitude,
        default_lon: loc.longitude,
      });
      NirikshanApp.applyTheme(theme);
      NirikshanApp.showToast("Preferences saved.");
    } catch (err) {
      NirikshanApp.showToast(err.message);
    }
  });
});
