/**
 * EcoSort AI Frontend Configuration
 *
 * Centralizes the FastAPI backend base URL so no other JS file hardcodes API endpoints.
 * For production Vercel deployment, set PRODUCTION_API_URL to your deployed ecosort-backend URL
 * (for example: "https://ecosort-backend.vercel.app").
 */
(function (global) {
  const PRODUCTION_API_URL = "https://ecosort-backend-steel.vercel.app";

  const isLocalHost =
    global.location.hostname === "localhost" ||
    global.location.hostname === "127.0.0.1" ||
    global.location.protocol === "file:";

  const resolvedBaseUrl =
    (global.ECOSORT_API_URL && String(global.ECOSORT_API_URL).trim()) ||
    (isLocalHost ? "http://127.0.0.1:8000" : PRODUCTION_API_URL);

  global.EcoSortConfig = Object.freeze({
    API_BASE_URL: resolvedBaseUrl.replace(/\/+$/, ""),
    MAX_UPLOAD_SIZE_MB: 8,
    MAX_UPLOAD_BYTES: 8 * 1024 * 1024,
    ALLOWED_IMAGE_TYPES: ["image/jpeg", "image/png", "image/webp"],
    ALLOWED_IMAGE_EXTENSIONS: [".jpg", ".jpeg", ".png", ".webp"],
  });
})(window);
