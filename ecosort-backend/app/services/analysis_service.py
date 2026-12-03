"""Image validation, temporary processing, and analysis persistence service."""

import io
from pathlib import Path
import tempfile
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.analysis import WasteAnalysis
from app.models.user import User
from app.schemas.analysis import GeminiWasteAnalysisSchema
from app.services.gemini_service import (
    GeminiConfigurationError,
    GeminiServiceError,
    GeminiWasteAnalyzer,
)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


async def validate_and_read_image(file: UploadFile) -> Tuple[bytes, str]:
    """Validate uploaded image extension, size limit, and actual binary format."""
    settings = get_settings()
    max_bytes = settings.max_upload_bytes

    filename = (file.filename or "").strip()
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    # Read in bounded chunks into a spooled temporary buffer (never stored permanently on disk).
    chunks = bytearray()
    chunk_size = 256 * 1024
    with tempfile.SpooledTemporaryFile(max_size=max_bytes) as temp_buf:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            if len(chunks) + len(chunk) > max_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Image exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
                )
            chunks.extend(chunk)
            temp_buf.write(chunk)

    raw_bytes = bytes(chunks)
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    # Verify the actual binary format using Pillow.
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img_check:
            width, height = img_check.size
            if width < 1 or height < 1:
                raise ValueError("Invalid image dimensions.")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file. Please upload a valid JPG, PNG, or WEBP image.",
        ) from exc

    mime_type = FORMAT_TO_MIME.get(img_format)
    if not mime_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Actual image content must be JPEG, PNG, or WEBP.",
        )

    return raw_bytes, mime_type


def run_and_save_analysis(
    *,
    db: Session,
    user: User,
    analyzer: GeminiWasteAnalyzer,
    image_bytes: bytes,
    mime_type: str,
) -> WasteAnalysis:
    """Analyze validated image bytes via Gemini and persist the result in PostgreSQL."""
    try:
        ai_result: GeminiWasteAnalysisSchema = analyzer.analyze_image(image_bytes, mime_type)
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except GeminiServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    record = WasteAnalysis(
        user_id=user.id,
        item_name=ai_result.identification.item_name[:200],
        waste_category=ai_result.classification.category[:100],
        image_reference=None,  # No permanent local filesystem image storage on serverless
        ai_result=ai_result.model_dump(mode="json"),
        confidence=ai_result.identification.confidence,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
