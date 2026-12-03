/**
 * EcoSort AI Analysis History Controller
 */
(function (global) {
  const api = global.EcoSortAPI;

  function renderHistory(data) {
    const grid = document.getElementById("history-grid");
    const countLabel = document.getElementById("history-count-label");
    const items = data.items || [];

    if (countLabel) {
      countLabel.textContent = `${data.total || items.length} saved ${
        (data.total || items.length) === 1 ? "analysis" : "analyses"
      }`;
    }

    if (items.length === 0) {
      grid.innerHTML = `
        <div class="card" style="grid-column: 1 / -1; text-align: center; padding: 40px;">
          <h3>No matching analyses found</h3>
          <p style="color: var(--text-muted); margin-bottom: 18px;">
            Upload an image of food scraps, leftovers, or packaging to create your first analysis.
          </p>
          <a href="analyze.html" class="btn btn-primary">Analyze Waste Image</a>
        </div>
      `;
      return;
    }

    grid.innerHTML = "";
    items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "card history-card";

      const thumbHtml = item.image_reference
        ? `<img class="real-thumb" src="${api.escapeHtml(item.image_reference)}" alt="${api.escapeHtml(item.item_name)}">`
        : `<img src="assets/icons/compost.svg" alt="" style="width: 42px; height: 42px;">
           <span style="font-size: 0.8rem; font-weight: 600; color: var(--dark-green);">${api.escapeHtml(item.waste_category)}</span>`;

      const dateStr = new Date(item.created_at).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
      });

      card.innerHTML = `
        <div>
          <div class="history-thumb">${thumbHtml}</div>
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 12px 0 8px;">
            <span class="badge badge-green">${api.escapeHtml(item.waste_category)}</span>
            <span style="font-size: 0.8rem; color: var(--text-light);">${dateStr}</span>
          </div>
          <h3 style="margin-bottom: 6px; font-size: 1.08rem;">${api.escapeHtml(item.item_name)}</h3>
          <p style="margin: 0; font-size: 0.9rem; color: var(--text-muted);">${api.escapeHtml(item.summary)}</p>
        </div>
        <div class="history-card-actions">
          <a href="results.html?id=${encodeURIComponent(item.id)}" class="btn btn-primary btn-sm" style="flex: 1;">View Details</a>
          <button type="button" class="btn btn-danger btn-sm delete-analysis-btn" data-id="${api.escapeHtml(item.id)}">Delete</button>
        </div>
      `;
      grid.appendChild(card);
    });

    document.querySelectorAll(".delete-analysis-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        btn.disabled = true;
        btn.textContent = "Deleting...";
        try {
          await api.deleteAnalysis(id);
          api.showToast("Analysis deleted from your history.");
          loadHistory();
        } catch (err) {
          btn.disabled = false;
          btn.textContent = "Delete";
          api.showToast(err.message || "Failed to delete analysis.", true);
        }
      });
    });
  }

  async function loadHistory() {
    const search = document.getElementById("history-search").value.trim();
    const category = document.getElementById("history-category").value;
    const alertEl = document.getElementById("history-alert");

    try {
      if (alertEl) alertEl.classList.add("hidden");
      const data = await api.listAnalyses({ search, category, limit: 50 });
      renderHistory(data);
    } catch (err) {
      if (alertEl) {
        alertEl.textContent = err.message || "Could not load analysis history.";
        alertEl.classList.remove("hidden");
      }
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!api.getToken()) return;

    const searchInput = document.getElementById("history-search");
    const categorySelect = document.getElementById("history-category");

    let debounceTimer = null;
    if (searchInput) {
      searchInput.addEventListener("input", () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(loadHistory, 260);
      });
    }
    if (categorySelect) {
      categorySelect.addEventListener("change", loadHistory);
    }

    loadHistory();
  });
})(window);
