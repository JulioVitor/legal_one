# backend/app/schemas/platform.py
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class OrganizationListItem(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    status: str
    plan_name: str | None
    subscription_status: str | None
    trial_ends_at: datetime | None
    users_count: int


class OrganizationDetail(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    status: str
    plan_name: str | None
    plan_code: str | None
    subscription_status: str | None
    trial_ends_at: datetime | None
    current_period_end: datetime | None
    storage_used_bytes: int
    users_count: int


class SubscriptionRequestItem(BaseModel):
    id: uuid.UUID
    organization_name: str
    plan_name: str
    status: str
    requested_at: datetime
    admin_notes: str | None


class ApproveRequestPayload(BaseModel):
    current_period_end: datetime


class RejectRequestPayload(BaseModel):
    admin_notes: str


class SuspendPayload(BaseModel):
    reason: str


class ReactivatePayload(BaseModel):
    reason: str