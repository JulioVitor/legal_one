# backend/app/models/plan.py
from decimal import Decimal

from sqlalchemy import JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Plan(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Planos de assinatura (catálogo global, sem RLS).
    Solo, Escritório, Professional.
    """
    __tablename__ = "plans"

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_brl: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    trial_days: Mapped[int] = mapped_column(nullable=False, server_default="15")
    # limits: {"max_users": 5, "storage_bytes": 10737418240}
    limits: Mapped[dict] = mapped_column(JSON, nullable=False)
    # features: ["dashboard_full", "reports", "csv_export", ...]
    features: Mapped[list] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default="true")