/**
 * EcoSort AI Image Upload & Gemini Analysis Controller
 */
(function (global) {
  const api = global.EcoSortAPI;
  const cfg = global.EcoSortConfig;

  let selectedFile = null;

  function showAnalyzeError(message) {
    const alertEl = document.getElementById("analyze-alert");
    if (!alertEl) return;
    alertEl.textContent = message;
    alertEl.classList.remove("hidden");
  }

  function clearAnalyzeError() {
    const alertEl = document.getElementById("analyze-alert");
    if (!alertEl) return;
    alertEl.classList.add("hidden");
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function validateFile(file) {
    if (!file) return "Please choose an image file.";
    const lowerName = (file.name || "").toLowerCase();
    const hasValidExt = cfg.ALLOWED_IMAGE_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    const hasValidMime = !file.type || cfg.ALLOWED_IMAGE_TYPES.includes(file.type.toLowerCase());

    if (!hasValidExt || !hasValidMime) {
      return "Unsupported image format. Please select a JPG, JPEG, PNG, or WEBP file.";
    }
    if (file.size <= 0) {
      return "Selected file is empty.";
    }
    if (file.size > cfg.MAX_UPLOAD_BYTES) {
      return `Image is too large (${formatBytes(file.size)}). Maximum allowed size is ${cfg.MAX_UPLOAD_SIZE_MB} MB.`;
    }
    return null;
  }

  function setSelectedFile(file) {
    clearAnalyzeError();
    const error = validateFile(file);
    if (error) {
      selectedFile = null;
      showAnalyzeError(error);
      return;
    }

    selectedFile = file;
    const previewBox = document.getElementById("image-preview-box");
    const previewImg = document.getElementById("preview-img");
    const filenameEl = document.getElementById("preview-filename");
    const filesizeEl = document.getElementById("preview-filesize");

    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      filenameEl.textContent = file.name;
      filesizeEl.textContent = formatBytes(file.size);
      previewBox.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  }

  function resetSelection() {
    selectedFile = null;
    const input = document.getElementById("waste-file-input");
    const previewBox = document.getElementById("image-preview-box");
    const previewImg = document.getElementById("preview-img");
    if (input) input.value = "";
    if (previewImg) previewImg.src = "";
    if (previewBox) previewBox.classList.add("hidden");
    clearAnalyzeError();
  }

  async function startAnalysis() {
    if (!selectedFile) {
      showAnalyzeError("Please select an image before starting AI analysis.");
      return;
    }
    clearAnalyzeError();

    const startBtn = document.getElementById("start-analysis-btn");
    const removeBtn = document.getElementById("remove-image-btn");
    const statusPanel = document.getElementById("upload-status-panel");
    const statusText = document.getElementById("analysis-status-text");
    const progressFill = document.getElementById("analysis-progress-fill");

    startBtn.disabled = true;
    removeBtn.disabled = true;
    statusPanel.classList.remove("hidden");
    progressFill.style.width = "10%";
    statusText.textContent = "Uploading image securely...";

    try {
      const record = await api.uploadWasteImageWithProgress(selectedFile, (pct) => {
        const clamped = Math.max(10, Math.min(85, Math.round(pct * 0.85)));
        progressFill.style.width = `${clamped}%`;
        if (pct >= 100) {
          statusText.textContent = "Analyzing waste items with Google Gemini AI...";
        }
      });

      progressFill.style.width = "100%";
      statusText.textContent = "Analysis complete! Loading results...";
      global.sessionStorage.setItem("ecosort_last_analysis", JSON.stringify(record));
      global.location.href = `results.html?id=${encodeURIComponent(record.id)}`;
    } catch (err) {
      statusPanel.classList.add("hidden");
      showAnalyzeError(err.message || "AI analysis failed. Please try again.");
    } finally {
      startBtn.disabled = false;
      removeBtn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const dropzone = document.getElementById("upload-dropzone");
    const fileInput = document.getElementById("waste-file-input");
    const removeBtn = document.getElementById("remove-image-btn");
    const startBtn = document.getElementById("start-analysis-btn");

    if (!dropzone || !fileInput) return;

    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        fileInput.click();
      }
    });

    fileInput.addEventListener("change", (e) => {
      if (e.target.files && e.target.files[0]) {
        setSelectedFile(e.target.files[0]);
      }
    });

    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });

    dropzone.addEventListener("dragleave", () => {
      dropzone.classList.remove("dragover");
    });

    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        setSelectedFile(e.dataTransfer.files[0]);
      }
    });

    removeBtn.addEventListener("click", resetSelection);
    startBtn.addEventListener("click", startAnalysis);
  });
})(window);
