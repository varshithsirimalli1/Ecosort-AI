/**
 * EcoSort AI Centralized Fetch API Client
 */
(function (global) {
  const TOKEN_KEY = "ecosort_access_token";
  const USER_KEY = "ecosort_user";
  const THEME_KEY = "ecosort_theme";

  function getApiBase() {
    const base = global.EcoSortConfig ? global.EcoSortConfig.API_BASE_URL : "";
    if (!base) {
      throw new Error(
        "Backend API URL is not configured. Update PRODUCTION_API_URL in js/config.js."
      );
    }
    return base;
  }

  function getToken() {
    return global.localStorage.getItem(TOKEN_KEY) || "";
  }

  function setSession(token, user) {
    if (token) {
      global.localStorage.setItem(TOKEN_KEY, token);
    }
    if (user) {
      global.localStorage.setItem(USER_KEY, JSON.stringify(user));
    }
  }

  function clearSession() {
    global.localStorage.removeItem(TOKEN_KEY);
    global.localStorage.removeItem(USER_KEY);
  }

  function getStoredUser() {
    try {
      const raw = global.localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function applyTheme(theme) {
    const chosen = theme || global.localStorage.getItem(THEME_KEY) || "light";
    global.localStorage.setItem(THEME_KEY, chosen);
    document.body.classList.remove("theme-eco", "theme-dark");
    if (chosen === "eco") {
      document.body.classList.add("theme-eco");
    } else if (chosen === "dark") {
      document.body.classList.add("theme-dark");
    }
  }

  function showToast(message, isError = false) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast" + (isError ? " toast-error" : "");
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3600);
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  async function request(path, options = {}) {
    const base = getApiBase();
    const url = `${base}${path}`;
    const headers = Object.assign({}, options.headers || {});
    const token = getToken();

    if (token && !headers.Authorization) {
      headers.Authorization = `Bearer ${token}`;
    }

    if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    let response;
    try {
      response = await fetch(url, {
        method: options.method || "GET",
        headers,
        body:
          options.body && !(options.body instanceof FormData) && typeof options.body !== "string"
            ? JSON.stringify(options.body)
            : options.body,
        credentials: "include",
      });
    } catch (networkErr) {
      throw new Error(
        "Unable to reach the EcoSort AI backend server. Please verify the backend is running."
      );
    }

    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await response.json().catch(() => null);
    }

    if (!response.ok) {
      if (response.status === 401 && !options.skipAuthRedirect) {
        clearSession();
        if (document.body.dataset.requireAuth === "true") {
          global.location.href = "login.html";
        }
      }
      const message =
        (data && (data.detail || data.message)) ||
        `Request failed with status ${response.status}.`;
      const err = new Error(message);
      err.status = response.status;
      throw err;
    }

    return data;
  }

  function uploadWasteImageWithProgress(file, onProgress) {
    const base = getApiBase();
    const token = getToken();

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${base}/api/analyze`, true);
      xhr.withCredentials = true;
      if (token) {
        xhr.setRequestHeader("Authorization", `Bearer ${token}`);
      }

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && typeof onProgress === "function") {
          const pct = Math.round((event.loaded / event.total) * 100);
          onProgress(pct);
        }
      };

      xhr.onload = () => {
        let data = null;
        try {
          data = JSON.parse(xhr.responseText || "null");
        } catch {
          data = null;
        }
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(data);
        } else {
          if (xhr.status === 401) {
            clearSession();
            global.location.href = "login.html";
          }
          const msg =
            (data && (data.detail || data.message)) ||
            `Analysis failed (HTTP ${xhr.status}).`;
          reject(new Error(msg));
        }
      };

      xhr.onerror = () => {
        reject(new Error("Network error while uploading image to EcoSort AI backend."));
      };

      const formData = new FormData();
      formData.append("file", file);
      xhr.send(formData);
    });
  }

  global.EcoSortAPI = {
    getToken,
    setSession,
    clearSession,
    getStoredUser,
    applyTheme,
    showToast,
    escapeHtml,
    uploadWasteImageWithProgress,
    register: (payload) =>
      request("/api/auth/register", { method: "POST", body: payload, skipAuthRedirect: true }),
    login: (payload) =>
      request("/api/auth/login", { method: "POST", body: payload, skipAuthRedirect: true }),
    logout: () => request("/api/auth/logout", { method: "POST", skipAuthRedirect: true }),
    getMe: () => request("/api/auth/me"),
    updatePassword: (payload) => request("/api/auth/password", { method: "PUT", body: payload }),
    getProfile: () => request("/api/profile"),
    updateProfile: (payload) => request("/api/profile", { method: "PUT", body: payload }),
    listAnalyses: (params = {}) => {
      const qs = new URLSearchParams();
      if (params.category) qs.set("category", params.category);
      if (params.search) qs.set("search", params.search);
      if (params.limit) qs.set("limit", String(params.limit));
      if (params.offset) qs.set("offset", String(params.offset));
      const suffix = qs.toString() ? `?${qs.toString()}` : "";
      return request(`/api/analyses${suffix}`);
    },
    getAnalysis: (id) => request(`/api/analyses/${encodeURIComponent(id)}`),
    deleteAnalysis: (id) => request(`/api/analyses/${encodeURIComponent(id)}`, { method: "DELETE" }),
    createAction: (payload) => request("/api/actions", { method: "POST", body: payload }),
    listActions: (analysisId) => {
      const suffix = analysisId ? `?analysis_id=${encodeURIComponent(analysisId)}` : "";
      return request(`/api/actions${suffix}`);
    },
    updateAction: (id, payload) =>
      request(`/api/actions/${encodeURIComponent(id)}`, { method: "PUT", body: payload }),
    getDashboardStats: () => request("/api/dashboard/stats"),
    getRecentAnalyses: (limit = 5) => request(`/api/dashboard/recent?limit=${limit}`),
    getEducationCategories: () =>
      request("/api/education/categories", { skipAuthRedirect: true }),
    getEducationTopics: () => request("/api/education/topics", { skipAuthRedirect: true }),
  };
})(window);
