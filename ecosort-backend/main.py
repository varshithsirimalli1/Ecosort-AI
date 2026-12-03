"""FastAPI application entry point for EcoSort AI backend (Vercel & local compatible)."""

import logging
from typing import Any, Dict

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import check_database_health
from app.routes import actions, analysis, auth, dashboard, education, history, profile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ecosort")

settings = get_settings()

app = FastAPI(
    title="EcoSort AI API",
    description=(
        "AI-Powered Food Waste Management and Environmental Awareness Platform API "
        "powered by FastAPI, Google Gemini, and Neon PostgreSQL."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return clean validation error messages without leaking internals."""
    first_error = exc.errors()[0] if exc.errors() else {}
    msg = first_error.get("msg", "Invalid request input.")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": msg, "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a safe generic error response for unexpected server failures."""
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


@app.get("/health", tags=["Health"])
def health_check() -> Dict[str, Any]:
    """Health check endpoint verifying service and database availability."""
    db_ok = check_database_health()
    return {
        "status": "ok",
        "service": "ecosort-backend",
        "database_connected": db_ok,
        "ai_configured": bool(settings.gemini_api_key),
    }


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(analysis.router)
app.include_router(history.router)
app.include_router(actions.router)
app.include_router(dashboard.router)
app.include_router(education.router)
