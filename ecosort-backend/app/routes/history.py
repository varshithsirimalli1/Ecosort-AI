"""Analysis history endpoints with strict user ownership checks."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import WasteAnalysis
from app.models.user import User
from app.schemas.analysis import (
    AnalysisListItemResponse,
    AnalysisListResponse,
    AnalysisRecordResponse,
)
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/api/analyses", tags=["Analysis History"])


def _build_summary(ai_result: dict) -> str:
    identification = ai_result.get("identification") or {}
    classification = ai_result.get("classification") or {}
    desc = str(identification.get("description") or "").strip()
    reason = str(classification.get("reason") or "").strip()
    text = desc or reason or "AI food-waste assessment saved."
    return text if len(text) <= 160 else text[:157].rstrip() + "..."


@router.get("", response_model=AnalysisListResponse)
def list_analyses(
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisListResponse:
    """List saved waste analyses belonging exclusively to the authenticated user."""
    base_filter = [WasteAnalysis.user_id == current_user.id]
    if category:
        base_filter.append(WasteAnalysis.waste_category == category.strip())
    if search:
        pattern = f"%{search.strip()}%"
        base_filter.append(WasteAnalysis.item_name.ilike(pattern))

    total = db.execute(select(func.count(WasteAnalysis.id)).where(*base_filter)).scalar_one()

    rows = (
        db.execute(
            select(WasteAnalysis)
            .where(*base_filter)
            .order_by(WasteAnalysis.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    items = [
        AnalysisListItemResponse(
            id=row.id,
            item_name=row.item_name,
            waste_category=row.waste_category,
            image_reference=row.image_reference,
            confidence=row.confidence,
            summary=_build_summary(row.ai_result or {}),
            created_at=row.created_at,
        )
        for row in rows
    ]
    return AnalysisListResponse(items=items, total=total)


@router.get("/{analysis_id}", response_model=AnalysisRecordResponse)
def get_analysis_detail(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisRecordResponse:
    """Fetch a single saved analysis owned by the authenticated user."""
    record = db.execute(
        select(WasteAnalysis).where(
            WasteAnalysis.id == analysis_id,
            WasteAnalysis.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found.",
        )
    return AnalysisRecordResponse.model_validate(record)


@router.delete("/{analysis_id}", status_code=status.HTTP_200_OK)
def delete_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Delete a saved analysis owned by the authenticated user."""
    record = db.execute(
        select(WasteAnalysis).where(
            WasteAnalysis.id == analysis_id,
            WasteAnalysis.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found.",
        )

    db.delete(record)
    db.commit()
    return {"message": "Analysis deleted successfully."}
