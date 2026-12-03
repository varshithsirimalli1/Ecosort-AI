"""Authentication routes: register, login, logout, and current user."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.profile import UserPreference, UserProfile
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    PasswordUpdateRequest,
    UserLoginRequest,
    UserPublic,
    UserRegisterRequest,
)
from app.security.authentication import create_access_token, hash_password, verify_password
from app.security.dependencies import AUTH_COOKIE_NAME, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _set_auth_cookie(response: Response, token: str, max_age: int) -> None:
    settings = get_settings()
    samesite_mode = "none" if settings.cookie_secure else "lax"
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=samesite_mode,
        max_age=max_age,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserRegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Register a new EcoSort AI user with default profile and preferences."""
    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id, preferences={}))
    db.add(UserPreference(user_id=user.id, notifications_enabled=True, theme="light"))

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    db.refresh(user)
    token, expires_in = create_access_token(str(user.id), user.email)
    _set_auth_cookie(response, token, expires_in)

    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserPublic.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
def login_user(
    payload: UserLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate an existing user and issue a JWT access token."""
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, expires_in = create_access_token(str(user.id), user.email)
    _set_auth_cookie(response, token, expires_in)

    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserPublic.model_validate(user),
    )


@router.post("/logout")
def logout_user(response: Response) -> dict[str, str]:
    """Clear authentication cookie for the current session."""
    settings = get_settings()
    samesite_mode = "none" if settings.cookie_secure else "lax"
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=samesite_mode,
    )
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=UserPublic)
def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    """Return the authenticated user's public account details."""
    return UserPublic.model_validate(current_user)


@router.put("/password")
def update_password(
    payload: PasswordUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Update the authenticated user's password after verifying the current password."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.add(current_user)
    db.commit()
    return {"message": "Password updated successfully."}
