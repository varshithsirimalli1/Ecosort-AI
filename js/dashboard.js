/**
 * EcoSort AI Dashboard & EcoScore Controller
 */
(function (global) {
  const api = global.EcoSortAPI;

  function formatDate(isoString) {
    if (!isoString) return "";
    const dt = new Date(isoString);
    return dt.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }

  function renderDashboardStats(stats, user) {
    const welcomeEl = document.getElementById("dashboard-welcome");
    if (welcomeEl && user && user.full_name) {
      welcomeEl.textContent = `Welcome back, ${user.full_name}!`;
    }

    document.getElementById("stat-total-analyses").textContent = stats.total_analyses ?? 0;
    document.getElementById("stat-categories-count").textContent = stats.categories_analyzed_count ?? 0;
    document.getElementById("stat-prevention-reviewed").textContent =
      stats.prevention_suggestions_reviewed ?? 0;
    document.getElementById("stat-composting-confirmed").textContent =
      stats.composting_actions_confirmed ?? 0;
    document.getElementById("stat-recycling-confirmed").textContent =
      stats.recycling_actions_confirmed ?? 0;

    // EcoScore
    const tier = stats.tier || {};
    document.getElementById("ecoscore-value").textContent = stats.ecoscore ?? 0;
    document.getElementById("ecoscore-level-badge").textContent = tier.level || "Seedling";
    document.getElementById("ecoscore-level-desc").textContent = tier.description || "";

    const pct = tier.progress_percent ?? 0;
    document.getElementById("ecoscore-ring").style.setProperty("--pct", String(pct));
    document.getElementById("ecoscore-progress-fill").style.width = `${pct}%`;

    const nextThreshold = tier.next_level_threshold;
    document.getElementById("ecoscore-progress-label").textContent = nextThreshold
      ? `Progress toward ${nextThreshold} pts`
      : "Top EcoScore tier reached!";
    document.getElementById("ecoscore-next-points").textContent = nextThreshold
      ? `${tier.points_to_next_level} pts to go`
      : "Max level";

    const formula = stats.scoring_formula || {};
    document.getElementById("ecoscore-rule-text").textContent = formula.rule || "";
    const weightsEl = document.getElementById("ecoscore-weights");
    weightsEl.innerHTML = "";
    Object.entries(formula.weights || {}).forEach(([actionType, pts]) => {
      const badge = document.createElement("span");
      badge.className = "badge badge-green";
      badge.textContent = `${actionType}: +${pts} pts`;
      weightsEl.appendChild(badge);
    });

    // Achievements
    const achievementsGrid = document.getElementById("achievements-grid");
    achievementsGrid.innerHTML = "";
    (stats.achievements || []).forEach((item) => {
      const card = document.createElement("div");
      card.className = "achievement-item" + (item.unlocked ? " unlocked" : "");
      card.innerHTML = `
        <div class="achievement-title">${item.unlocked ? "&#10003; " : ""}${api.escapeHtml(item.title)}</div>
        <div class="achievement-desc">${api.escapeHtml(item.description)}</div>
      `;
      achievementsGrid.appendChild(card);
    });

    // Recent confirmed activities
    const activitiesList = document.getElementById("recent-activities-list");
    const activities = stats.recent_activities || [];
    if (activities.length === 0) {
      activitiesList.innerHTML =
        '<p style="color: var(--text-light); margin: 0;">No confirmed actions yet. Analyze waste and confirm actions you complete to earn EcoScore points.</p>';
    } else {
      activitiesList.innerHTML = "";
      activities.forEach((act) => {
        const row = document.createElement("div");
        row.className = "recent-item";
        row.innerHTML = `
          <div>
            <div class="recent-item-title">${api.escapeHtml(act.action_description)}</div>
            <div class="recent-item-meta">${api.escapeHtml(act.action_type)} &bull; ${formatDate(act.completed_at)}</div>
          </div>
          <span class="badge badge-green">+${act.points} pts</span>
        `;
        activitiesList.appendChild(row);
      });
    }

    // Category breakdown
    const catList = document.getElementById("category-breakdown-list");
    const breakdownEntries = Object.entries(stats.category_breakdown || {});
    if (breakdownEntries.length === 0) {
      catList.innerHTML = '<p style="color: var(--text-light); margin: 0;">No categories analyzed yet.</p>';
    } else {
      catList.innerHTML = "";
      breakdownEntries.forEach(([category, count]) => {
        const row = document.createElement("div");
        row.className = "recent-item";
        row.innerHTML = `
          <span class="recent-item-title">${api.escapeHtml(category)}</span>
          <span class="badge badge-blue">${count} ${count === 1 ? "analysis" : "analyses"}</span>
        `;
        catList.appendChild(row);
      });
    }

    // Progress timeline
    const timelineList = document.getElementById("progress-timeline-list");
    const timeline = stats.progress_timeline || [];
    if (timeline.length === 0) {
      timelineList.innerHTML =
        '<p style="color: var(--text-light); margin: 0;">Confirm an environmental action to begin your daily progress log.</p>';
    } else {
      timelineList.innerHTML = "";
      timeline
        .slice()
        .reverse()
        .forEach((day) => {
          const row = document.createElement("div");
          row.className = "recent-item";
          row.innerHTML = `
            <div>
              <div class="recent-item-title">${api.escapeHtml(day.date)}</div>
              <div class="recent-item-meta">${day.actions} confirmed ${day.actions === 1 ? "action" : "actions"}</div>
            </div>
            <span class="badge badge-green">+${day.points} pts</span>
          `;
          timelineList.appendChild(row);
        });
    }
  }

  function renderRecentAnalyses(items) {
    const listEl = document.getElementById("recent-analyses-list");
    if (!items || items.length === 0) {
      listEl.innerHTML =
        '<p style="color: var(--text-light); margin: 0;">No analyses saved yet. <a href="analyze.html" style="color: var(--primary); font-weight: 600;">Upload your first waste image</a>.</p>';
      return;
    }

    listEl.innerHTML = "";
    items.forEach((item) => {
      const row = document.createElement("div");
      row.className = "recent-item";
      row.innerHTML = `
        <div>
          <div class="recent-item-title">${api.escapeHtml(item.item_name)}</div>
          <div class="recent-item-meta">${api.escapeHtml(item.waste_category)} &bull; ${formatDate(item.created_at)}</div>
        </div>
        <a href="results.html?id=${encodeURIComponent(item.id)}" class="btn btn-outline btn-sm">View</a>
      `;
      listEl.appendChild(row);
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    if (!api.getToken()) return;
    const alertEl = document.getElementById("dashboard-alert");

    try {
      const [user, stats, recent] = await Promise.all([
        api.getMe(),
        api.getDashboardStats(),
        api.getRecentAnalyses(5),
      ]);
      renderDashboardStats(stats, user);
      renderRecentAnalyses(recent);
    } catch (err) {
      if (alertEl) {
        alertEl.textContent = err.message || "Failed to load dashboard data.";
        alertEl.classList.remove("hidden");
      }
    }
  });
})(window);
