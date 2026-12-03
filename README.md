# EcoSort AI — Frontend (`ecosort-frontend`)

Responsive **HTML5 + CSS3 + Vanilla JavaScript** frontend for **EcoSort AI**, communicating with the FastAPI backend via Fetch API.

## Pages Included

- `index.html` — Landing page, platform overview, how it works, features, and environmental awareness
- `login.html` & `register.html` — Account authentication
- `dashboard.html` — Protected dashboard with database-backed stats, EcoScore tier/formula, achievements, and recent activity
- `analyze.html` — Drag-and-drop waste image uploader (JPG, JPEG, PNG, WEBP up to 8 MB) with progress and AI status
- `results.html` — 12 structured AI recommendation cards, food safety caution banner, JSON download, and action confirmation
- `history.html` — Filterable/searchable personal analysis history with View Details and Delete
- `education.html` — Environmental education topics and 8-category waste classification guide
- `profile.html` — Profile editing (coarse region only), theme & notification preferences, password update, and logout

## Local Development

1. Ensure `ecosort-backend` is running on `http://127.0.0.1:8000` (configured automatically in `js/config.js` for localhost).
2. Serve `ecosort-frontend/` using any static HTTP server on port `5500`, for example:
   ```bash
   python -m http.server 5500
   ```
3. Open `http://localhost:5500/index.html` in your browser.

## Deploying to Vercel (`ecosort-frontend`)

1. Update `PRODUCTION_API_URL` in `js/config.js` to your deployed `ecosort-backend` URL (e.g., `https://ecosort-backend.vercel.app`).
2. Push `ecosort-frontend/` to its own GitHub repository (`ecosort-frontend`).
3. Import the repository into Vercel as a static project (no build step required; `vercel.json` sets security headers).
4. Add your deployed frontend URL to `FRONTEND_URL` and `ALLOWED_ORIGINS` in the `ecosort-backend` Vercel environment variables.
