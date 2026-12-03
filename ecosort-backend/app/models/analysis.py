"""Waste analysis ORM model storing structured Gemini JSONB results."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WasteAnalysis(Base):
    """Persisted AI waste analysis record for a user."""

    __tablename__ = "waste_analyses"
    __table_args__ = (
        Index("ix_waste_analyses_user_created", "user_id", "created_at"),
        Index("ix_waste_analyses_user_category", "user_id", "waste_category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    waste_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    image_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)
    ai_result: Mapped[dict] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[str] = mapped_column(String(32), default="low", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="analyses")
    actions: Mapped[list["WasteAction"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
