"""Scorecard and ScoreItem models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Scorecard(Base):
    __tablename__ = "scorecards"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
    )
    interviewer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    overall_rating: Mapped[float | None] = mapped_column(
        Numeric(3, 2), nullable=True
    )
    recommendation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    interview: Mapped["Interview"] = relationship(
        "Interview", back_populates="scorecards"
    )
    score_items: Mapped[list["ScoreItem"]] = relationship(
        "ScoreItem", back_populates="scorecard", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Scorecard {self.id} rating={self.overall_rating}>"


class ScoreItem(Base):
    __tablename__ = "score_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    scorecard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("scorecards.id", ondelete="CASCADE"),
        nullable=False,
    )
    dimension: Mapped[str] = mapped_column(String(100), nullable=False)
    rating: Mapped[float | None] = mapped_column(Numeric(3, 2), nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    scorecard: Mapped["Scorecard"] = relationship(
        "Scorecard", back_populates="score_items"
    )

    def __repr__(self) -> str:
        return f"<ScoreItem {self.dimension!r} rating={self.rating}>"
