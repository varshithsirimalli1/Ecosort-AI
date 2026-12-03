/**
 * EcoSort AI Analysis Results & Action Confirmation Controller
 */
(function (global) {
  const api = global.EcoSortAPI;
  let currentRecord = null;

  function renderList(elementId, items, emptyFallback) {
    const ul = document.getElementById(elementId);
    if (!ul) return;
    ul.innerHTML = "";
    const list = Array.isArray(items) && items.length > 0 ? items : [emptyFallback];
    list.forEach((entry) => {
      const li = document.createElement("li");
      li.textContent = entry;
      ul.appendChild(li);
    });
  }

  function renderAnalysis(record) {
    currentRecord = record;
    const ai = record.ai_result || {};
    const idInfo = ai.identification || {};
    const clsInfo = ai.classification || {};
    const safety = ai.food_safety || {};
    const compost = ai.composting || {};
    const recycling = ai.recycling || {};

    document.getElementById("results-timestamp").textContent =
      `Analyzed on ${new Date(record.created_at).toLocaleString()}`;

    document.getElementById("res-item-name").textContent =
      idInfo.item_name || record.item_name || "Analyzed Item";
    document.getElementById("res-item-description").textContent = idInfo.description || "";
    document.getElementById("res-category-badge").textContent =
      clsInfo.category || record.waste_category;
    document.getElementById("res-confidence-badge").textContent =
      `Confidence: ${idInfo.confidence || record.confidence || "low"}`;

    // Safety banner
    const safetyStatus = safety.status || "uncertain";
    document.getElementById("res-safety-status").textContent = safetyStatus.replace(/_/g, " ");
    document.getElementById("res-safety-advice").textContent =
      safety.advice ||
      "Visual inspection cannot confirm food safety. Follow reliable food-safety guidelines.";
    const safetyBanner = document.getElementById("safety-banner");
    if (safetyStatus === "not_for_consumption") {
      safetyBanner.classList.add("not-for-consumption");
    }

    // 12 structured cards
    document.getElementById("card-identified-item").textContent =
      `${idInfo.item_name || record.item_name} — ${idInfo.description || ""}`;
    document.getElementById("card-waste-category").textContent =
      clsInfo.category || record.waste_category;
    document.getElementById("card-category-reason").textContent = clsInfo.reason || "";
    document.getElementById("card-confidence-detail").textContent =
      `Confidence level: ${(idInfo.confidence || record.confidence || "low").toUpperCase()}. ` +
      "Higher confidence indicates clearer visual cues; low or medium confidence warrants careful manual verification.";
    document.getElementById("card-safety-detail").textContent =
      safety.advice || "Never rely solely on a photo to judge whether food is safe to eat.";

    renderList(
      "list-waste-prevention",
      ai.waste_prevention,
      "No specific prevention tips provided for this item."
    );
    renderList(
      "list-reuse-options",
      ai.reuse_options,
      "No safe reuse options identified for this item."
    );

    document.getElementById("res-compost-suitable").textContent = compost.suitable || "uncertain";
    renderList(
      "list-composting",
      compost.guidance,
      "Verify whether your home or municipal compost system accepts this material."
    );

    const materials = Array.isArray(recycling.materials) && recycling.materials.length > 0
      ? recycling.materials.join(", ")
      : "None clearly identified";
    document.getElementById("res-recycling-materials").textContent = materials;
    renderList(
      "list-recycling",
      recycling.guidance,
      "Check your local municipal recycling guidelines before placing packaging in a recycling bin."
    );

    renderList(
      "list-disposal",
      ai.disposal,
      "Dispose of non-recyclable, non-compostable waste responsibly in general waste."
    );
    renderList(
      "list-environmental-impact",
      ai.environmental_impact,
      "Proper separation helps prevent landfill methane and packaging contamination."
    );
    renderList(
      "list-additional-tips",
      ai.additional_tips,
      "Keep organic scraps and clean dry packaging separated."
    );
    renderList(
      "list-uncertainty-notes",
      ai.uncertainty_notes,
      "No major visual uncertainties noted, though local disposal rules and food storage history cannot be seen in a photo."
    );

    document.getElementById("results-content").classList.remove("hidden");
  }

  function buildActionDescription(actionType, ai) {
    const itemName = (ai.identification && ai.identification.item_name) || "analyzed waste";
    const map = {
      prevention: ai.waste_prevention && ai.waste_prevention[0],
      reuse: ai.reuse_options && ai.reuse_options[0],
      composting: ai.composting && ai.composting.guidance && ai.composting.guidance[0],
      recycling: ai.recycling && ai.recycling.guidance && ai.recycling.guidance[0],
      disposal: ai.disposal && ai.disposal[0],
    };
    const snippet = map[actionType] || `Completed ${actionType} action for ${itemName}`;
    return `${actionType.toUpperCase()} (${itemName}): ${snippet}`.slice(0, 480);
  }

  function markButtonCompleted(btn) {
    btn.disabled = true;
    btn.textContent = "Confirmed & Recorded ✓";
    btn.classList.remove("btn-secondary");
    btn.classList.add("btn-primary");
  }

  async function loadExistingActions(analysisId) {
    try {
      const res = await api.listActions(analysisId);
      const completedTypes = new Set(
        (res.items || [])
          .filter((a) => a.status === "completed")
          .map((a) => a.action_type)
      );
      document.querySelectorAll(".confirm-action-btn").forEach((btn) => {
        if (completedTypes.has(btn.dataset.actionType)) {
          markButtonCompleted(btn);
        }
      });
    } catch {
      // Non-fatal
    }
  }

  function initDownloadAndButtons() {
    const saveBtn = document.getElementById("save-analysis-btn");
    if (saveBtn) {
      saveBtn.addEventListener("click", () => {
        api.showToast("This analysis is saved in your personal history.");
      });
    }

    const downloadBtn = document.getElementById("download-result-btn");
    if (downloadBtn) {
      downloadBtn.addEventListener("click", () => {
        if (!currentRecord) return;
        const blob = new Blob([JSON.stringify(currentRecord, null, 2)], {
          type: "application/json",
        });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `ecosort-analysis-${currentRecord.id}.json`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
        api.showToast("Downloaded structured analysis JSON.");
      });
    }

    document.querySelectorAll(".confirm-action-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!currentRecord) return;
        const actionType = btn.dataset.actionType;
        btn.disabled = true;
        btn.textContent = "Confirming...";

        try {
          await api.createAction({
            analysis_id: currentRecord.id,
            action_type: actionType,
            action_description: buildActionDescription(actionType, currentRecord.ai_result || {}),
            status: "completed",
          });
          markButtonCompleted(btn);
          api.showToast(`Confirmed ${actionType} action! EcoScore updated.`);
        } catch (err) {
          btn.disabled = false;
          btn.textContent = "Mark Suggested Action as Completed";
          api.showToast(err.message || "Could not record action.", true);
        }
      });
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    if (!api.getToken()) return;
    initDownloadAndButtons();

    const params = new URLSearchParams(global.location.search);
    const analysisId = params.get("id");
    const alertEl = document.getElementById("results-alert");

    try {
      let record = null;
      if (analysisId) {
        record = await api.getAnalysis(analysisId);
      } else {
        const cached = global.sessionStorage.getItem("ecosort_last_analysis");
        if (cached) {
          const parsed = JSON.parse(cached);
          record = parsed && parsed.id ? await api.getAnalysis(parsed.id) : parsed;
        }
      }

      if (!record) {
        throw new Error("No analysis selected. Upload an image or pick an entry from History.");
      }

      renderAnalysis(record);
      await loadExistingActions(record.id);
    } catch (err) {
      if (alertEl) {
        alertEl.textContent = err.message || "Unable to load analysis details.";
        alertEl.classList.remove("hidden");
      }
    }
  });
})(window);
