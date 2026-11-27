/* Shared Fetch API wrapper for Nirikshan Navigator */
const NirikshanAPI = (() => {
  async function request(url, options = {}) {
    const controller = new AbortController();
    const timeoutMs = options.timeoutMs || 15000;
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const resp = await fetch(url, {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        signal: controller.signal,
        ...options,
      });

      const payload = await resp.json().catch(() => null);
      if (!resp.ok || !payload || payload.ok === false) {
        const msg =
          (payload && payload.error && payload.error.message) ||
          `Request failed (HTTP ${resp.status})`;
        const err = new Error(msg);
        err.code = (payload && payload.error && payload.error.code) || "HTTP_ERROR";
        err.status = resp.status;
        throw err;
      }
      return payload;
    } catch (err) {
      if (err.name === "AbortError") {
        throw new Error("Request timed out. Please retry.");
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }
  }

  return {
    get: (url) => request(url, { method: "GET" }),
    post: (url, body) => request(url, { method: "POST", body: JSON.stringify(body || {}) }),
    del: (url) => request(url, { method: "DELETE" }),
  };
})();
