/* CleanRoute AI Commute Comparison Controller */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("commuteForm");
  const resultsEl = document.getElementById("commuteResults");

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    resultsEl.innerHTML = '<div class="skeleton" style="height:260px;"></div>';

    try {
      const res = await NirikshanAPI.post("/api/commute/compare", {
        origin: document.getElementById("commuteOrigin").value.trim(),
        destination: document.getElementById("commuteDest").value.trim(),
        preferred_mode: document.getElementById("commutePref").value,
      });
      const d = res.data;
      const rec = d.recommended;

      resultsEl.innerHTML = `
        <div class="stack-md">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; flex-wrap:wrap;">
            <div>
              <h2 class="card-title">Recommended Alternative: ${NirikshanApp.escapeHtml(rec.label)}</h2>
              <p class="card-subtitle">
                ${NirikshanApp.escapeHtml(d.origin.name)} &rarr; ${NirikshanApp.escapeHtml(d.destination.name)}
                &bull; <strong>${d.straight_line_distance_km} km</strong> (${NirikshanApp.escapeHtml(d.distance_label)})
              </p>
            </div>
            <span class="badge badge-good">Score: ${rec.score} / 100</span>
          </div>

          <div class="banner banner-info">
            <span>${NirikshanApp.escapeHtml(d.why_recommended)} (Grid US AQI: ${d.air_quality_context.us_aqi ?? "Unavailable"}, PM2.5: ${d.air_quality_context.pm2_5 !== null ? `${d.air_quality_context.pm2_5} µg/m³` : "Not available"})</span>
          </div>

          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Mode</th>
                  <th>Est. Time</th>
                  <th>Rel. Exposure</th>
                  <th>Est. CO₂</th>
                  <th>CO₂ Saved vs Car</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody>
                ${(d.options || [])
                  .map(
                    (o) => `
                  <tr>
                    <td><strong>${NirikshanApp.escapeHtml(o.label)}</strong><div style="font-size:11.5px; color:var(--text-secondary);">${NirikshanApp.escapeHtml(o.tradeoff)}</div></td>
                    <td>${o.estimated_time_min} min</td>
                    <td>${o.relative_exposure_index !== null ? o.relative_exposure_index : "Not available"}</td>
                    <td>${o.co2_emissions_g} g</td>
                    <td>${o.co2_saved_vs_car_g} g</td>
                    <td><strong>${o.score}</strong></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>

          <p style="margin:0; font-size:12px; color:var(--text-secondary);">
            <strong>Scoring Method:</strong> ${NirikshanApp.escapeHtml(d.scoring_algorithm)}
          </p>
        </div>
      `;
    } catch (err) {
      resultsEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  });
});
