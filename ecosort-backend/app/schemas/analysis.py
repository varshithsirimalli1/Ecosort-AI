"""Structured AI waste analysis schemas and API response models."""

from datetime import datetime
from typing import List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_WASTE_CATEGORIES = (
    "Edible Surplus Food",
    "Fruit and Vegetable Scraps",
    "Cooked Food Waste",
    "Spoiled or Questionable Food",
    "Dairy and Animal-Based Food Waste",
    "Food Packaging",
    "Mixed Waste",
    "Unknown or Uncertain Waste",
)

WasteCategoryLiteral = Literal[
    "Edible Surplus Food",
    "Fruit and Vegetable Scraps",
    "Cooked Food Waste",
    "Spoiled or Questionable Food",
    "Dairy and Animal-Based Food Waste",
    "Food Packaging",
    "Mixed Waste",
    "Unknown or Uncertain Waste",
]


class IdentificationSchema(BaseModel):
    """Identified food or waste item from the uploaded image."""

    item_name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    confidence: Literal["low", "medium", "high"] = "low"

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, value: object) -> str:
        text = str(value or "low").strip().lower()
        return text if text in {"low", "medium", "high"} else "low"


class ClassificationSchema(BaseModel):
    """Waste classification into one of EcoSort AI's standard categories."""

    category: WasteCategoryLiteral = "Unknown or Uncertain Waste"
    reason: str = Field(..., min_length=1)

    @field_validator("category", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> str:
        raw = str(value or "").strip()
        for allowed in ALLOWED_WASTE_CATEGORIES:
            if raw.lower() == allowed.lower():
                return allowed
        return "Unknown or Uncertain Waste"


class FoodSafetySchema(BaseModel):
    """Food safety guidance ensuring no unsafe visual freshness guarantees."""

    status: Literal["uncertain", "caution_advised", "not_for_consumption"] = "uncertain"
    advice: str = Field(..., min_length=1)

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value: object) -> str:
        raw = str(value or "uncertain").strip().lower()
        if raw in {"uncertain", "caution_advised", "not_for_consumption"}:
            return raw
        return "caution_advised"


class CompostingSchema(BaseModel):
    """Composting suitability and practical guidance."""

    suitable: Literal["yes", "no", "conditional", "uncertain"] = "uncertain"
    guidance: List[str] = Field(default_factory=list)

    @field_validator("suitable", mode="before")
    @classmethod
    def normalize_suitable(cls, value: object) -> str:
        raw = str(value or "uncertain").strip().lower()
        if raw in {"yes", "no", "conditional", "uncertain"}:
            return raw
        return "uncertain"


class RecyclingSchema(BaseModel):
    """Packaging/material recycling identification and general guidance."""

    materials: List[str] = Field(default_factory=list)
    guidance: List[str] = Field(default_factory=list)


class GeminiWasteAnalysisSchema(BaseModel):
    """Exact structured JSON schema returned by Gemini and validated by Pydantic."""

    identification: IdentificationSchema
    classification: ClassificationSchema
    food_safety: FoodSafetySchema
    waste_prevention: List[str] = Field(default_factory=list)
    reuse_options: List[str] = Field(default_factory=list)
    composting: CompostingSchema
    recycling: RecyclingSchema
    disposal: List[str] = Field(default_factory=list)
    environmental_impact: List[str] = Field(default_factory=list)
    additional_tips: List[str] = Field(default_factory=list)
    uncertainty_notes: List[str] = Field(default_factory=list)


class AnalysisRecordResponse(BaseModel):
    """Full persisted analysis returned to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    item_name: str
    waste_category: str
    image_reference: Optional[str] = None
    confidence: str
    ai_result: GeminiWasteAnalysisSchema
    created_at: datetime


class AnalysisListItemResponse(BaseModel):
    """Compact analysis summary for history and recent activity lists."""

    id: uuid.UUID
    item_name: str
    waste_category: str
    image_reference: Optional[str] = None
    confidence: str
    summary: str
    created_at: datetime


class AnalysisListResponse(BaseModel):
    """Paginated list of user analyses."""

    items: List[AnalysisListItemResponse]
    total: int
