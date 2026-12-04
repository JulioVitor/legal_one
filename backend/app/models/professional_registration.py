# backend/app/models/professional_registration.py
import uuid

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ProfessionalRegistration(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "professional_registrations"

    # Nota: esta tabela NÃO tem organization_id porque o OAB é vinculado
    # ao user (que pode, no futuro, ter memberships em várias orgs).
    # A visibilidade é controlada via RLS (join com memberships).
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="OAB"
    )  # OAB (futuro: CRM, CRC, etc.)
    number: Mapped[str] = mapped_column(String(20), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False)  # UF
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="active"
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id", "type", "number", "state", name="uq_prof_reg_user_type_number_state"
        ),
    )