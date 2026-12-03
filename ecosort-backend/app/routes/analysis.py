"""AI waste image analysis endpoint."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.analysis import AnalysisRecordResponse
from app.security.dependencies import enforce_analyze_rate_limit
from app.services.analysis_service import run_and_save_analysis, validate_and_read_image
from app.services.gemini_service import GeminiWasteAnalyzer, get_gemini_analyzer

router = APIRouter(prefix="/api", tags=["AI Waste Analysis"])


@router.post(
    "/analyze",
    response_model=AnalysisRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
async def analyze_waste_image(
    file: UploadFile = File(...),
    current_user: User = Depends(enforce_analyze_rate_limit),
    db: Session = Depends(get_db),
    analyzer: GeminiWasteAnalyzer = Depends(get_gemini_analyzer),
) -> AnalysisRecordResponse:
    """Validate an uploaded image, analyze it with Google Gemini, and save to PostgreSQL."""
    image_bytes, mime_type = await validate_and_read_image(file)
    record = run_and_save_analysis(
        db=db,
        user=current_user,
        analyzer=analyzer,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )
    return AnalysisRecordResponse.model_validate(record)
