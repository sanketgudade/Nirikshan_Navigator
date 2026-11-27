/* Shared App Shell: Theme, Location State, City Search, Geolocation, XSS-safe Utilities */
const NirikshanApp = (() => {
  const LOC_STORAGE_KEY = "nirikshan_location_v1";
  const THEME_STORAGE_KEY = "nirikshan_theme_v1";

  const DEFAULT_LOCATION = {
    city: "Pune, Maharashtra, India",
    latitude: 18.5204,
    longitude: 73.8567,
    source: "default",
  };

  function escapeHtml(val) {
    if (val === null || val === undefined) return "";
    return String(val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message) {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4200);
  }

  function getLocation() {
    try {
      const raw = localStorage.getItem(LOC_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (typeof parsed.latitude === "number" && typeof parsed.longitude === "number") {
          return parsed;
        }
      }
    } catch (_) {
      /* ignore */
    }
    return { ...DEFAULT_LOCATION };
  }

  function setLocation(loc) {
    const clean = {
      city: loc.city || `${loc.latitude}, ${loc.longitude}`,
      latitude: Number(loc.latitude),
      longitude: Number(loc.longitude),
      source: loc.source || "search",
    };
    localStorage.setItem(LOC_STORAGE_KEY, JSON.stringify(clean));
    updateTopbarLocation(clean);
    window.dispatchEvent(new CustomEvent("nirikshan:location-changed", { detail: clean }));
  }

  function updateTopbarLocation(loc) {
    const textEl = document.getElementById("currentLocationText");
    if (textEl) textEl.textContent = loc.city;
  }

  function setLastUpdated(isoString) {
    const el = document.getElementById("lastUpdatedPill");
    if (!el) return;
    if (!isoString) {
      el.textContent = "Updated: —";
      return;
    }
    const dt = new Date(isoString);
    const label = Number.isNaN(dt.getTime())
      ? isoString
      : dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    el.textContent = `Updated: ${label}`;
  }

  function applyTheme(theme) {
    const mode = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", mode);
    localStorage.setItem(THEME_STORAGE_KEY, mode);
    const labelEl = document.getElementById("themeToggleLabel");
    if (labelEl) labelEl.textContent = mode === "dark" ? "Light" : "Dark";
  }

  function getAqiBadgeClass(usAqi) {
    if (usAqi === null || usAqi === undefined) return "badge-info";
    if (usAqi <= 50) return "badge-good";
    if (usAqi <= 100) return "badge-moderate";
    if (usAqi <= 150) return "badge-high";
    return "badge-severe";
  }

  function requestBrowserLocation(onSuccess) {
    if (!navigator.geolocation) {
      showToast("Browser geolocation is unavailable. Use manual city search.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const loc = {
          city: `My Location (${pos.coords.latitude.toFixed(2)}, ${pos.coords.longitude.toFixed(2)})`,
          latitude: Number(pos.coords.latitude.toFixed(4)),
          longitude: Number(pos.coords.longitude.toFixed(4)),
          source: "geolocation",
        };
        setLocation(loc);
        showToast("Location updated using browser geolocation.");
        if (typeof onSuccess === "function") onSuccess(loc);
      },
      () => {
        showToast("Location permission denied or unavailable. Please search your city manually.");
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  }

  function initShell() {
    applyTheme(localStorage.getItem(THEME_STORAGE_KEY) || "dark");
    updateTopbarLocation(getLocation());

    const themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "dark";
        const next = current === "dark" ? "light" : "dark";
        applyTheme(next);
        NirikshanAPI.post("/api/preferences", { theme: next }).catch(() => {});
      });
    }

    // Mobile Sidebar Drawer
    const menuBtn = document.getElementById("mobileMenuBtn");
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const closeDrawer = () => {
      sidebar?.classList.remove("open");
      backdrop?.classList.remove("open");
      menuBtn?.setAttribute("aria-expanded", "false");
    };
    if (menuBtn && sidebar) {
      menuBtn.addEventListener("click", () => {
        const opening = !sidebar.classList.contains("open");
        sidebar.classList.toggle("open", opening);
        backdrop?.classList.toggle("open", opening);
        menuBtn.setAttribute("aria-expanded", opening ? "true" : "false");
      });
      backdrop?.addEventListener("click", closeDrawer);
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") closeDrawer();
      });
    }

    // Global City Search
    const searchInput = document.getElementById("globalCitySearch");
    const searchBtn = document.getElementById("globalSearchBtn");
    const dropdown = document.getElementById("searchDropdown");
    let debounceTimer = null;

    const setDropdownOpen = (isOpen) => {
      dropdown?.classList.toggle("hidden", !isOpen);
      searchInput?.setAttribute("aria-expanded", isOpen ? "true" : "false");
    };

    async function performSearch() {
      const q = (searchInput?.value || "").trim();
      if (q.length < 2) {
        setDropdownOpen(false);
        return;
      }
      try {
        const res = await NirikshanAPI.get(`/api/geocode?city=${encodeURIComponent(q)}`);
        const items = res.data.results || [];
        if (!dropdown) return;
        if (!items.length) {
          dropdown.innerHTML = '<div style="padding:10px 14px; font-size:13px; color:var(--text-secondary);">No matching locations found.</div>';
          setDropdownOpen(true);
          return;
        }
        dropdown.innerHTML = items
          .map(
            (it, idx) => `
            <button type="button" class="search-result-btn" data-idx="${idx}" role="option">
              <span>${escapeHtml(it.display_name)}</span>
              <span style="font-size:11.5px; color:var(--text-secondary);">${it.latitude}, ${it.longitude}</span>
            </button>`
          )
          .join("");
        setDropdownOpen(true);

        dropdown.querySelectorAll(".search-result-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            const chosen = items[Number(btn.dataset.idx)];
            setLocation({
              city: chosen.display_name || chosen.name,
              latitude: chosen.latitude,
              longitude: chosen.longitude,
              source: "search",
            });
            setDropdownOpen(false);
            if (searchInput) searchInput.value = "";
          });
        });
      } catch (err) {
        if (dropdown) {
          dropdown.innerHTML = `<div style="padding:10px 14px; font-size:13px; color:#F87171;">${escapeHtml(err.message)}</div>`;
          setDropdownOpen(true);
        }
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(performSearch, 320);
      });
      searchInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          performSearch();
        } else if (e.key === "ArrowDown" && dropdown && !dropdown.classList.contains("hidden")) {
          const firstOpt = dropdown.querySelector(".search-result-btn");
          if (firstOpt) {
            e.preventDefault();
            firstOpt.focus();
          }
        } else if (e.key === "Escape") {
          setDropdownOpen(false);
        }
      });
    }
    dropdown?.addEventListener("keydown", (e) => {
      const opts = Array.from(dropdown.querySelectorAll(".search-result-btn"));
      const idx = opts.indexOf(document.activeElement);
      if (e.key === "ArrowDown" && idx >= 0 && idx < opts.length - 1) {
        e.preventDefault();
        opts[idx + 1].focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (idx > 0) opts[idx - 1].focus();
        else searchInput?.focus();
      } else if (e.key === "Escape") {
        setDropdownOpen(false);
        searchInput?.focus();
      }
    });
    searchBtn?.addEventListener("click", performSearch);

    document.addEventListener("click", (e) => {
      if (dropdown && !e.target.closest(".search-wrap")) {
        setDropdownOpen(false);
      }
    });

    // Permission-based Geolocation button
    const geoBtn = document.getElementById("geolocateBtn");
    geoBtn?.addEventListener("click", () => requestBrowserLocation());
  }

  document.addEventListener("DOMContentLoaded", initShell);

  return {
    escapeHtml,
    showToast,
    getLocation,
    setLocation,
    setLastUpdated,
    applyTheme,
    getAqiBadgeClass,
    requestBrowserLocation,
  };
})();
