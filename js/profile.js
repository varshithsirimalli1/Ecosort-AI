/**
 * EcoSort AI User Profile & Settings Controller
 */
(function (global) {
  const api = global.EcoSortAPI;

  function showProfileAlert(message, type = "success") {
    const el = document.getElementById("profile-alert");
    if (!el) return;
    el.textContent = message;
    el.className = `alert alert-${type}`;
    el.classList.remove("hidden");
  }

  async function loadProfile() {
    try {
      const profile = await api.getProfile();
      document.getElementById("profile-full-name").value = profile.full_name || "";
      document.getElementById("profile-email").value = profile.email || "";
      document.getElementById("profile-region").value = profile.location_region || "";
      document.getElementById("profile-compost-access").value =
        (profile.preferences && profile.preferences.compost_access) || "none";
      document.getElementById("profile-theme").value = profile.theme || "light";
      document.getElementById("profile-notifications").checked = Boolean(
        profile.notifications_enabled
      );
      api.applyTheme(profile.theme);
    } catch (err) {
      showProfileAlert(err.message || "Failed to load profile settings.", "error");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!api.getToken()) return;

    const profileForm = document.getElementById("profile-form");
    const passwordForm = document.getElementById("password-form");
    const logoutBtn = document.getElementById("profile-logout-btn");

    loadProfile();

    if (profileForm) {
      profileForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const saveBtn = document.getElementById("save-profile-btn");
        saveBtn.disabled = true;
        saveBtn.textContent = "Saving...";

        try {
          const payload = {
            full_name: document.getElementById("profile-full-name").value.trim(),
            location_region: document.getElementById("profile-region").value.trim() || null,
            preferences: {
              compost_access: document.getElementById("profile-compost-access").value,
            },
            theme: document.getElementById("profile-theme").value,
            notifications_enabled: document.getElementById("profile-notifications").checked,
          };
          const updated = await api.updateProfile(payload);
          api.applyTheme(updated.theme);
          showProfileAlert("Profile and preferences saved successfully.", "success");
          api.showToast("Profile updated.");
        } catch (err) {
          showProfileAlert(err.message || "Failed to update profile.", "error");
        } finally {
          saveBtn.disabled = false;
          saveBtn.textContent = "Save Profile Settings";
        }
      });
    }

    if (passwordForm) {
      passwordForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = document.getElementById("save-password-btn");
        const current_password = document.getElementById("current-password").value;
        const new_password = document.getElementById("new-password").value;
        const confirm_new_password = document.getElementById("confirm-new-password").value;

        if (new_password.length < 8) {
          showProfileAlert("New password must be at least 8 characters.", "error");
          return;
        }
        if (new_password !== confirm_new_password) {
          showProfileAlert("New password and confirmation do not match.", "error");
          return;
        }

        btn.disabled = true;
        btn.textContent = "Updating...";

        try {
          await api.updatePassword({ current_password, new_password, confirm_new_password });
          passwordForm.reset();
          showProfileAlert("Password updated successfully.", "success");
          api.showToast("Password updated.");
        } catch (err) {
          showProfileAlert(err.message || "Could not update password.", "error");
        } finally {
          btn.disabled = false;
          btn.textContent = "Update Password";
        }
      });
    }

    if (logoutBtn && global.EcoSortAuth) {
      logoutBtn.addEventListener("click", global.EcoSortAuth.handleLogout);
    }
  });
})(window);
