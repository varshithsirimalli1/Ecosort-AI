"""Waste action confirmation and tracking routes."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.action import WasteAction
from app.models.analysis import WasteAnalysis
from app.models.user import User
from app.schemas.action import (
    ActionCreateRequest,
    ActionListResponse,
    ActionResponse,
    ActionUpdateRequest,
)
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/api/actions", tags=["Waste Actions"])


@router.post("", response_model=ActionResponse, status_code=status.HTTP_201_CREATED)
def create_action(
    payload: ActionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Create and optionally confirm a sustainable waste-management action."""
    if payload.analysis_id is not None:
        analysis = db.execute(
            select(WasteAnalysis).where(
                WasteAnalysis.id == payload.analysis_id,
                WasteAnalysis.user_id == current_user.id,
            )
        ).scalar_one_or_none()
        if analysis is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced analysis was not found for your account.",
            )

    completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None
    action = WasteAction(
        user_id=current_user.id,
        analysis_id=payload.analysis_id,
        action_type=payload.action_type,
        action_description=payload.action_description,
        status=payload.status,
        completed_at=completed_at,
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return ActionResponse.model_validate(action)


@router.get("", response_model=ActionListResponse)
def list_actions(
    analysis_id: Optional[uuid.UUID] = Query(default=None),
    action_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionListResponse:
    """List waste actions belonging to the authenticated user."""
    filters = [WasteAction.user_id == current_user.id]
    if analysis_id is not None:
        filters.append(WasteAction.analysis_id == analysis_id)
    if action_type:
        filters.append(WasteAction.action_type == action_type.strip())
    if status_filter:
        filters.append(WasteAction.status == status_filter.strip())

    rows = (
        db.execute(
            select(WasteAction).where(*filters).order_by(WasteAction.created_at.desc())
        )
        .scalars()
        .all()
    )
    return ActionListResponse(
        items=[ActionResponse.model_validate(row) for row in rows],
        total=len(rows),
    )


@router.put("/{action_id}", response_model=ActionResponse)
def update_action(
    action_id: uuid.UUID,
    payload: ActionUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionResponse:
    """Update an action's status or description for the authenticated user."""
    action = db.execute(
        select(WasteAction).where(
            WasteAction.id == action_id,
            WasteAction.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if action is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Action not found.",
        )

    if payload.action_description is not None:
        action.action_description = payload.action_description

    if payload.status is not None:
        action.status = payload.status
        if payload.status == "completed":
            action.completed_at = action.completed_at or datetime.now(timezone.utc)
        else:
            action.completed_at = None

    db.add(action)
    db.commit()
    db.refresh(action)
    return ActionResponse.model_validate(action)
