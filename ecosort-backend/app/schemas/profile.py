"""User profile and preference schemas."""

from datetime import datetime
from typing import Any, Dict, Literal, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


class ProfileResponse(BaseModel):
    """Combined user profile and preferences response."""

    id: uuid.UUID
    full_name: str
    email: str
    location_region: Optional[str] = None
    preferences: Dict[str, Any] = Field(default_factory=dict)
    notifications_enabled: bool = True
    theme: str = "light"
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    """Payload for updating user profile and preferences."""

    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    location_region: Optional[str] = Field(default=None, max_length=120)
    preferences: Optional[Dict[str, Any]] = None
    notifications_enabled: Optional[bool] = None
    theme: Optional[Literal["light", "dark", "eco"]] = None

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("location_region")
    @classmethod
    def clean_region(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        return cleaned or None
