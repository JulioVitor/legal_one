# backend/app/models/organization_suspension.py
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class OrganizationSuspension(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Histórico de suspensões de organizações.
    Cada suspensão tem motivo, responsável e data. A reativação preenche lifted_*.
    """
    __tablename__ = "organization_suspensions"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    suspended_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    suspended_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    lifted_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )
    lifted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    lift_reason: Mapped[str | None] = mapped_column(Text, nullable=True)