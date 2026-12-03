"""Pydantic schemas for EcoSort AI API requests and responses."""

from app.schemas.action import ActionCreateRequest, ActionResponse, ActionUpdateRequest
from app.schemas.analysis import (
    ALLOWED_WASTE_CATEGORIES,
    AnalysisListItemResponse,
    AnalysisListResponse,
    AnalysisRecordResponse,
    GeminiWasteAnalysisSchema,
)
from app.schemas.auth import (
    AuthResponse,
    PasswordUpdateRequest,
    UserLoginRequest,
    UserPublic,
    UserRegisterRequest,
)
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest

__all__ = [
    "ActionCreateRequest",
    "ActionResponse",
    "ActionUpdateRequest",
    "ALLOWED_WASTE_CATEGORIES",
    "AnalysisListItemResponse",
    "AnalysisListResponse",
    "AnalysisRecordResponse",
    "AuthResponse",
    "GeminiWasteAnalysisSchema",
    "PasswordUpdateRequest",
    "ProfileResponse",
    "ProfileUpdateRequest",
    "UserLoginRequest",
    "UserPublic",
    "UserRegisterRequest",
]
