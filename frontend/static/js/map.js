/* Interactive Pollution Map Controller (Leaflet + OpenStreetMap + Open-Meteo Grid Estimates) */
document.addEventListener("DOMContentLoaded", () => {
  const mapEl = document.getElementById("pollutionMap");
  const detailsEl = document.getElementById("mapDetailsPanel");
  const refreshBtn = document.getElementById("mapRefreshBtn");
  const useLocBtn = document.getElementById("mapUseMyLocBtn");

  if (typeof L === "undefined") {
    detailsEl.innerHTML = '<div class="banner banner-error">Leaflet.js failed to load. Check network access for map tiles.</div>';
    return;
  }

  const initialLoc = NirikshanApp.getLocation();
  const map = L.map(mapEl).setView([initialLoc.latitude, initialLoc.longitude], 11);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);

  let activeMarker = null;
  let activeCircle = null;

  async function inspectPoint(lat, lon, label) {
    detailsEl.innerHTML = '<div class="skeleton" style="height:220px;"></div>';
    try {
      const res = await NirikshanAPI.get(
        `/api/air-quality?latitude=${lat}&longitude=${lon}&city=${encodeURIComponent(label)}`
      );
      const d = res.data;
      const color = d.aqi_info.color || "#22D3EE";

      if (activeMarker) map.removeLayer(activeMarker);
      if (activeCircle) map.removeLayer(activeCircle);

      activeCircle = L.circle([lat, lon], {
        color,
        fillColor: color,
        fillOpacity: 0.22,
        radius: 5500, // ~11 km grid diameter visual indicator
      }).addTo(map);

      activeMarker = L.circleMarker([lat, lon], {
        radius: 10,
        color: "#F8FAFC",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(map);

      const popupText = `
        <strong>${NirikshanApp.escapeHtml(d.city)}</strong><br>
        <em>City-level modelled estimate (Open-Meteo)</em><br>
        US AQI: <strong>${d.us_aqi !== null ? d.us_aqi : "Unavailable"}</strong> (${NirikshanApp.escapeHtml(d.aqi_info.category)})<br>
        PM2.5: ${d.pollutants.pm2_5 !== null ? `${d.pollutants.pm2_5} µg/m³` : "Not available"}
      `;
      activeMarker.bindPopup(popupText).openPopup();
      map.setView([lat, lon], Math.max(map.getZoom(), 11));

      const p = d.pollutants;
      detailsEl.innerHTML = `
        <div>
          <strong style="font-size:17px;">${NirikshanApp.escapeHtml(d.city)}</strong>
          <div style="font-size:12px; color:var(--text-secondary);">Lat ${d.coordinates.latitude}, Lon ${d.coordinates.longitude}</div>
        </div>
        <div style="display:flex; align-items:center; gap:12px;">
          <span style="font-size:34px; font-weight:800; color:${color};">${d.us_aqi !== null ? d.us_aqi : "N/A"}</span>
          <div>
            <span class="badge ${NirikshanApp.getAqiBadgeClass(d.us_aqi)}">${NirikshanApp.escapeHtml(d.aqi_info.category)}</span>
            <div style="font-size:12px; color:var(--text-secondary); margin-top:4px;">US EPA AQI</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <tbody>
              <tr><td>PM2.5</td><td>${p.pm2_5 !== null ? `${p.pm2_5} µg/m³` : "Not available"}</td></tr>
              <tr><td>PM10</td><td>${p.pm10 !== null ? `${p.pm10} µg/m³` : "Not available"}</td></tr>
              <tr><td>O₃</td><td>${p.ozone !== null ? `${p.ozone} µg/m³` : "Not available"}</td></tr>
              <tr><td>NO₂</td><td>${p.nitrogen_dioxide !== null ? `${p.nitrogen_dioxide} µg/m³` : "Not available"}</td></tr>
              <tr><td>SO₂</td><td>${p.sulphur_dioxide !== null ? `${p.sulphur_dioxide} µg/m³` : "Not available"}</td></tr>
              <tr><td>CO</td><td>${p.carbon_monoxide !== null ? `${p.carbon_monoxide} µg/m³` : "Not available"}</td></tr>
            </tbody>
          </table>
        </div>
        <p style="margin:0; font-size:12px; color:var(--text-secondary);">
          ${NirikshanApp.escapeHtml(d.provenance.resolution_note)}
        </p>
      `;
    } catch (err) {
      detailsEl.innerHTML = `<div class="banner banner-error">${NirikshanApp.escapeHtml(err.message)}</div>`;
    }
  }

  map.on("click", (e) => {
    const lat = Number(e.latlng.lat.toFixed(4));
    const lon = Number(e.latlng.lng.toFixed(4));
    inspectPoint(lat, lon, `Selected Grid Point (${lat}, ${lon})`);
  });

  refreshBtn?.addEventListener("click", () => {
    const loc = NirikshanApp.getLocation();
    inspectPoint(loc.latitude, loc.longitude, loc.city);
  });

  useLocBtn?.addEventListener("click", () => {
    NirikshanApp.requestBrowserLocation((loc) => {
      inspectPoint(loc.latitude, loc.longitude, loc.city);
    });
  });

  window.addEventListener("nirikshan:location-changed", (e) => {
    inspectPoint(e.detail.latitude, e.detail.longitude, e.detail.city);
  });

  inspectPoint(initialLoc.latitude, initialLoc.longitude, initialLoc.city);
});
