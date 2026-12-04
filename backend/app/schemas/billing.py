# backend/app/schemas/billing.py
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class PlanResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    description: str | None = None
    price_brl: Decimal
    trial_days: int
    limits: dict
    features: list[str]

    model_config = {"from_attributes": True}


class SubscriptionResponse(BaseModel):
    status: str
    plan_code: str
    plan_name: str
    trial_ends_at: datetime | None = None
    current_period_end: datetime | None = None
    warnings: list[str] = []


class SubscriptionRequestCreate(BaseModel):
    plan_id: uuid.UUID


class SubscriptionRequestResponse(BaseModel):
    id: uuid.UUID
    plan_id: uuid.UUID
    plan_name: str
    status: str
    requested_at: datetime

    model_config = {"from_attributes": True}