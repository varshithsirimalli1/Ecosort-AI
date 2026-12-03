"""Dashboard statistics, EcoScore, and recent analyses endpoints."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import WasteAnalysis
from app.models.user import User
from app.routes.history import _build_summary
from app.schemas.analysis import AnalysisListItemResponse
from app.security.dependencies import get_current_user
from app.services.ecoscore_service import compute_dashboard_stats

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return real database-backed dashboard stats and EcoScore breakdown."""
    return compute_dashboard_stats(db, current_user)


@router.get("/recent", response_model=List[AnalysisListItemResponse])
def get_recent_analyses(
    limit: int = Query(default=5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AnalysisListItemResponse]:
    """Return the authenticated user's most recent waste analyses."""
    rows = (
        db.execute(
            select(WasteAnalysis)
            .where(WasteAnalysis.user_id == current_user.id)
            .order_by(WasteAnalysis.created_at.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )
    return [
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
