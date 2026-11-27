/* Multi-City Comparison Controller */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("compareCitiesForm");
  const cardsEl = document.getElementById("cityCompareCards");
  const errEl = document.getElementById("cityCompareError");
  let compareChart = null;

  async function compare() {
    const rawCities = [
      document.getElementById("cityInput1").value.trim(),
      document.getElementById("cityInput2").value.trim(),
      document.getElementById("cityInput3").value.trim(),
    ].filter(Boolean);

    if (rawCities.length < 2) {
      NirikshanApp.showToast("Please enter at least 2 cities to compare.");
      return;
    }

    errEl?.classList.add("hidden");
    cardsEl.innerHTML = '<div class="card skeleton" style="height:170px;"></div><div class="card skeleton" style="height:170px;"></div>';

    try {
      const res = await NirikshanAPI.post("/api/cities/compare", { cities: rawCities });
      const cities = res.data.cities || [];

      cardsEl.innerHTML = cities
        .map((c) => {
          if (c.error) {
            return `<article class="card"><h2 class="card-title">${NirikshanApp.escapeHtml(c.name)}</h2><div class="banner banner-error" style="margin-top:10px;">${NirikshanApp.escapeHtml(c.error)}</div></article>`;
          }
          const p = c.pollutants || {};
          const w = c.weather || {};
          return `
            <article class="card stack-md">
              <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div>
                  <h2 class="card-title">${NirikshanApp.escapeHtml(c.name)}</h2>
                  <p class="card-subtitle">US EPA AQI Standard</p>
                </div>
                <span class="badge ${NirikshanApp.getAqiBadgeClass(c.us_aqi)}">${NirikshanApp.escapeHtml(c.category)}</span>
              </div>
              <div style="font-size:34px; font-weight:800; color:${c.color || "var(--text-primary)"};">${c.us_aqi ?? "N/A"} <span style="font-size:13px; color:var(--text-secondary);">US AQI</span></div>
              <div style="font-size:13px; color:var(--text-secondary);">
                Dominant: <strong>${NirikshanApp.escapeHtml(c.dominant_pollutant || "Unavailable")}</strong><br>
                PM2.5: ${p.pm2_5 !== null ? `${p.pm2_5} µg/m³` : "Not available"} &bull; PM10: ${p.pm10 !== null ? `${p.pm10} µg/m³` : "Not available"}<br>
                Temp: ${w.temperature_c !== null ? `${w.temperature_c} °C` : "Not available"} &bull; Wind: ${w.wind_speed_kmh !== null ? `${w.wind_speed_kmh} km/h` : "Not available"}
              </div>
            </article>
          `;
        })
        .join("");

      const valid = cities.filter((c) => !c.error);
      if (typeof Chart !== "undefined" && valid.length) {
        compareChart?.destroy();
        compareChart = new Chart(document.getElementById("cityCompareChart"), {
          type: "bar",
          data: {
            labels: valid.map((c) => c.name),
            datasets: [
              { label: "US AQI", data: valid.map((c) => c.us_aqi ?? 0), backgroundColor: "#10B981" },
              { label: "PM2.5 (µg/m³)", data: valid.map((c) => c.pollutants?.pm2_5 ?? 0), backgroundColor: "#22D3EE" },
              { label: "PM10 (µg/m³)", data: valid.map((c) => c.pollutants?.pm10 ?? 0), backgroundColor: "#F59E0B" },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false },
        });
      }
    } catch (err) {
      errEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
      errEl.classList.remove("hidden");
      cardsEl.innerHTML = "";
    }
  }

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    compare();
  });

  compare();
});
