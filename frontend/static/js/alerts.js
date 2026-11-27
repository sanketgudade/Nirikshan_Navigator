/* Smart Alerts Management Controller */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("alertForm");
  const listEl = document.getElementById("alertsList");
  const notifBtn = document.getElementById("enableNotifBtn");
  const loc = NirikshanApp.getLocation();
  const cityInput = document.getElementById("alertCity");
  if (cityInput) cityInput.value = loc.city;

  notifBtn?.addEventListener("click", async () => {
    if (!("Notification" in window)) {
      NirikshanApp.showToast("Browser notifications are not supported here.");
      return;
    }
    const perm = await Notification.requestPermission();
    NirikshanApp.showToast(`Browser notification permission: ${perm}`);
  });

  async function loadAlerts() {
    listEl.innerHTML = '<div class="skeleton" style="height:80px;"></div>';
    try {
      const res = await NirikshanAPI.get("/api/alerts");
      const alerts = res.data.alerts || [];
      if (!alerts.length) {
        listEl.innerHTML = '<div class="empty-state">No alerts configured yet.</div>';
        return;
      }
      listEl.innerHTML = alerts
        .map(
          (a) => `
        <div class="banner banner-info">
          <div>
            <strong>${NirikshanApp.escapeHtml(a.city)}</strong> — ${NirikshanApp.escapeHtml(a.metric)} &ge; ${a.threshold}
            <div style="font-size:12px; color:var(--text-secondary);">
              Last triggered: ${a.last_triggered_at ? NirikshanApp.escapeHtml(a.last_triggered_at) : "Not triggered yet"}
            </div>
          </div>
          <button class="btn btn-danger" type="button" data-del="${a.id}">Delete</button>
        </div>`
        )
        .join("");

      listEl.querySelectorAll("[data-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await NirikshanAPI.del(`/api/alerts/${btn.dataset.del}`);
          NirikshanApp.showToast("Alert deleted.");
          loadAlerts();
        });
      });
    } catch (err) {
      listEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  }

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await NirikshanAPI.post("/api/alerts", {
        city: document.getElementById("alertCity").value.trim(),
        metric: document.getElementById("alertMetric").value,
        threshold: parseFloat(document.getElementById("alertThreshold").value),
      });
      NirikshanApp.showToast("Alert rule created.");
      loadAlerts();
    } catch (err) {
      NirikshanApp.showToast(err.message);
    }
  });

  loadAlerts();
});
