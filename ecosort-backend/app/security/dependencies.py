"""FastAPI security dependencies for authentication and rate limiting."""

from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from fastapi import Cookie, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.analysis import WasteAnalysis
from app.models.user import User
from app.security.authentication import decode_access_token

AUTH_COOKIE_NAME = "ecosort_access_token"
_bearer_scheme = HTTPBearer(auto_error=False)


def extract_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    cookie_token: Optional[str] = Cookie(default=None, alias=AUTH_COOKIE_NAME),
) -> str:
    """Extract JWT from Authorization Bearer header or HttpOnly cookie."""
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        return credentials.credentials.strip()
    if cookie_token:
        return cookie_token.strip()
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication credentials were not provided.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(extract_token),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate the current user from JWT and verify existence in PostgreSQL."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        token_type = payload.get("type")
        if not subject or token_type != "access":
            raise credentials_exception
        user_uuid = uuid.UUID(str(subject))
    except (jwt.InvalidTokenError, ValueError):
        raise credentials_exception

    user = db.execute(select(User).where(User.id == user_uuid)).scalar_one_or_none()
    if user is None:
        raise credentials_exception
    return user


def enforce_analyze_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Limit expensive AI analysis requests per user per minute using PostgreSQL."""
    settings = get_settings()
    limit = max(1, settings.analyze_rate_limit_per_minute)
    window_start = datetime.now(timezone.utc) - timedelta(minutes=1)

    recent_count = db.execute(
        select(func.count(WasteAnalysis.id)).where(
            WasteAnalysis.user_id == current_user.id,
            WasteAnalysis.created_at >= window_start,
        )
    ).scalar_one()

    if recent_count >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Rate limit exceeded: maximum {limit} AI analyses per minute. "
                "Please wait briefly before uploading another image."
            ),
        )
    return current_user
