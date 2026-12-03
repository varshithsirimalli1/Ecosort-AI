# EcoSort AI — Backend (`ecosort-backend`)

FastAPI REST API for **EcoSort AI**, providing authentication, user profiles, Google Gemini image-based food waste analysis, analysis history, confirmed action tracking, EcoScore analytics, and environmental education endpoints backed by **Neon PostgreSQL**.

## Architecture & Stack

- **Framework:** FastAPI + Pydantic v2
- **ORM & Migrations:** SQLAlchemy 2.0 + Alembic + `psycopg` (PostgreSQL only)
- **AI Service:** Google Gemini via official `google-genai` SDK (structured JSON output)
- **Authentication:** `bcrypt` password hashing + HS256 JWT (`Authorization: Bearer` & `HttpOnly` cookie support)
- **Image Processing:** In-memory/spooled temporary Pillow format & size validation (8 MB max, no permanent local disk storage)

## Project Structure

```text
ecosort-backend/
├── main.py
├── requirements.txt
├── vercel.json
├── .env.example
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_initial_schema.py
├── app/
│   ├── config.py
│   ├── database.py
│   ├── models/
│   ├── schemas/
│   ├── routes/
│   ├── services/
│   └── security/
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_analysis.py
    └── test_dashboard.py
```

## Local Setup

1. Copy `.env.example` to `.env` and fill in your credentials:
   - `DATABASE_URL`: Neon **pooled** connection string (used for normal API traffic)
   - `DIRECT_DATABASE_URL`: Neon **direct** connection string (used by Alembic migrations)
   - `GEMINI_API_KEY`: Your Google Gemini API key
   - `JWT_SECRET_KEY`: A strong random secret string
   - `FRONTEND_URL` & `ALLOWED_ORIGINS`: Your frontend URLs (e.g., `http://localhost:5500`)
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run Alembic migrations against Neon PostgreSQL:
   ```bash
   alembic upgrade head
   ```
4. Start the development server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
5. Run automated tests (uses mocked Gemini responses and an in-memory ORM test store):
   ```bash
   pytest -v
   ```

## EcoScore Formula

EcoScore points are awarded **only when a user explicitly confirms completing an environmental action**—never simply for generating an AI analysis:

- `prevention`: +15 pts
- `reuse`: +12 pts
- `composting`: +10 pts
- `recycling`: +8 pts
- `disposal`: +5 pts

## Deploying to Vercel (`ecosort-backend`)

1. Push `ecosort-backend/` to its own GitHub repository (`ecosort-backend`).
2. Import the repository into Vercel as a Python project (`main.py` is configured via `vercel.json`).
3. Configure all environment variables from `.env.example` in Vercel Project Settings (`ENVIRONMENT=production`, `COOKIE_SECURE=true`, `ALLOWED_ORIGINS=https://your-frontend.vercel.app`, `FRONTEND_URL=https://your-frontend.vercel.app`).
4. Ensure `alembic upgrade head` has been run against your Neon PostgreSQL database before serving traffic.
5. Verify deployment at `GET https://<your-backend>.vercel.app/health`.
