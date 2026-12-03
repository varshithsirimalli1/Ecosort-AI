"""User profile and preferences routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserPreference, UserProfile
from app.models.user import User
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/api/profile", tags=["Profile"])


def _ensure_profile_and_prefs(
    user: User, db: Session
) -> tuple[UserProfile, UserPreference]:
    profile = db.execute(
        select(UserProfile).where(UserProfile.user_id == user.id)
    ).scalar_one_or_none()
    prefs = db.execute(
        select(UserPreference).where(UserPreference.user_id == user.id)
    ).scalar_one_or_none()

    created = False
    if profile is None:
        profile = UserProfile(user_id=user.id, preferences={})
        db.add(profile)
        created = True
    if prefs is None:
        prefs = UserPreference(user_id=user.id, notifications_enabled=True, theme="light")
        db.add(prefs)
        created = True

    if created:
        db.commit()
        db.refresh(profile)
        db.refresh(prefs)

    return profile, prefs


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Return the authenticated user's profile and preferences."""
    profile, prefs = _ensure_profile_and_prefs(current_user, db)
    return ProfileResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        location_region=profile.location_region,
        preferences=profile.preferences or {},
        notifications_enabled=prefs.notifications_enabled,
        theme=prefs.theme,
        created_at=current_user.created_at,
        updated_at=profile.updated_at,
    )


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Update the authenticated user's profile and sustainability preferences."""
    profile, prefs = _ensure_profile_and_prefs(current_user, db)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name
        db.add(current_user)

    if "location_region" in payload.model_fields_set:
        profile.location_region = payload.location_region

    if payload.preferences is not None:
        profile.preferences = payload.preferences

    if payload.notifications_enabled is not None:
        prefs.notifications_enabled = payload.notifications_enabled

    if payload.theme is not None:
        prefs.theme = payload.theme

    db.add(profile)
    db.add(prefs)
    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    db.refresh(prefs)

    return ProfileResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        location_region=profile.location_region,
        preferences=profile.preferences or {},
        notifications_enabled=prefs.notifications_enabled,
        theme=prefs.theme,
        created_at=current_user.created_at,
        updated_at=profile.updated_at,
    )
