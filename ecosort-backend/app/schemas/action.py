"""Pydantic schemas for confirmed environmental actions."""

from datetime import datetime
from typing import List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

ActionTypeLiteral = Literal["prevention", "reuse", "composting", "recycling", "disposal"]
ActionStatusLiteral = Literal["pending", "completed"]


class ActionCreateRequest(BaseModel):
    """Payload to record or confirm a user environmental action."""

    analysis_id: Optional[uuid.UUID] = None
    action_type: ActionTypeLiteral
    action_description: str = Field(..., min_length=3, max_length=500)
    status: ActionStatusLiteral = "completed"

    @field_validator("action_description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Action description must be at least 3 characters.")
        return cleaned


class ActionUpdateRequest(BaseModel):
    """Payload to update an existing action status or description."""

    status: Optional[ActionStatusLiteral] = None
    action_description: Optional[str] = Field(default=None, min_length=3, max_length=500)


class ActionResponse(BaseModel):
    """Persisted waste-management action record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    analysis_id: Optional[uuid.UUID] = None
    action_type: str
    action_description: str
    status: str
    completed_at: Optional[datetime] = None
    created_at: datetime


class ActionListResponse(BaseModel):
    """List of actions for the authenticated user."""

    items: List[ActionResponse]
    total: int
