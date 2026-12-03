/**
 * EcoSort AI Authentication, Route Guard, and Navigation Logic
 */
(function (global) {
  const api = global.EcoSortAPI;

  function showAlert(el, message, type = "error") {
    if (!el) return;
    el.textContent = message;
    el.className = `alert alert-${type}`;
    el.classList.remove("hidden");
  }

  function hideAlert(el) {
    if (!el) return;
    el.classList.add("hidden");
  }

  function updateNavVisibility(isAuthenticated) {
    document.querySelectorAll("[data-auth-only]").forEach((el) => {
      el.classList.toggle("hidden", !isAuthenticated);
    });
    document.querySelectorAll("[data-guest-only]").forEach((el) => {
      el.classList.toggle("hidden", isAuthenticated);
    });
  }

  async function handleLogout() {
    try {
      await api.logout();
    } catch {
      // Clear local session regardless of network outcome
    }
    api.clearSession();
    api.showToast("You have been logged out.");
    global.location.href = "login.html";
  }

  function initNavbar() {
    const toggle = document.getElementById("nav-toggle");
    const navbar = document.getElementById("main-navbar");
    if (toggle && navbar) {
      toggle.addEventListener("click", () => {
        navbar.classList.toggle("open");
      });
    }

    const logoutBtn = document.getElementById("nav-logout-btn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", handleLogout);
    }
  }

  async function enforceAuthIfRequired() {
    const requiresAuth = document.body.dataset.requireAuth === "true";
    const token = api.getToken();

    if (!requiresAuth) {
      updateNavVisibility(Boolean(token));
      return;
    }

    if (!token) {
      global.location.href = "login.html";
      return;
    }

    try {
      const user = await api.getMe();
      api.setSession(token, user);
      updateNavVisibility(true);
    } catch {
      api.clearSession();
      global.location.href = "login.html";
    }
  }

  function initLoginForm() {
    const form = document.getElementById("login-form");
    if (!form) return;

    if (api.getToken()) {
      global.location.href = "dashboard.html";
      return;
    }

    const alertEl = document.getElementById("auth-alert");
    const submitBtn = document.getElementById("login-submit-btn");

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      hideAlert(alertEl);

      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;

      if (!email || !password) {
        showAlert(alertEl, "Please enter both your email address and password.");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Logging in...";

      try {
        const res = await api.login({ email, password });
        api.setSession(res.access_token, res.user);
        try {
          const profile = await api.getProfile();
          api.applyTheme(profile.theme);
        } catch {
          // Non-blocking theme fetch
        }
        global.location.href = "dashboard.html";
      } catch (err) {
        showAlert(alertEl, err.message || "Invalid email or password.");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Log In";
      }
    });
  }

  function initRegisterForm() {
    const form = document.getElementById("register-form");
    if (!form) return;

    if (api.getToken()) {
      global.location.href = "dashboard.html";
      return;
    }

    const alertEl = document.getElementById("auth-alert");
    const submitBtn = document.getElementById("register-submit-btn");

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      hideAlert(alertEl);

      const full_name = document.getElementById("register-full-name").value.trim();
      const email = document.getElementById("register-email").value.trim();
      const password = document.getElementById("register-password").value;
      const confirm_password = document.getElementById("register-confirm-password").value;

      if (full_name.length < 2) {
        showAlert(alertEl, "Please enter your full name (at least 2 characters).");
        return;
      }
      if (!email) {
        showAlert(alertEl, "Please enter a valid email address.");
        return;
      }
      if (password.length < 8) {
        showAlert(alertEl, "Password must be at least 8 characters long.");
        return;
      }
      if (password !== confirm_password) {
        showAlert(alertEl, "Password and confirm password do not match.");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Creating account...";

      try {
        const res = await api.register({ full_name, email, password, confirm_password });
        api.setSession(res.access_token, res.user);
        global.location.href = "dashboard.html";
      } catch (err) {
        showAlert(alertEl, err.message || "Registration failed.");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Create Account";
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    api.applyTheme();
    initNavbar();
    enforceAuthIfRequired();
    initLoginForm();
    initRegisterForm();
  });

  global.EcoSortAuth = { handleLogout };
})(window);
