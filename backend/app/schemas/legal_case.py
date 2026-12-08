import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class CaseCreate(BaseModel):
    client_id: uuid.UUID
    number: str
    title: str
    court: str | None = None
    status: Literal["active", "suspended", "archived", "won", "lost"] = "active"
    value: Decimal | None = None
    started_at: date
    description: str | None = None


class CaseUpdate(BaseModel):
    title: str | None = None
    court: str | None = None
    status: Literal["active", "suspended", "archived", "won", "lost"] | None = None
    value: Decimal | None = None
    closed_at: date | None = None
    description: str | None = None


class CaseResponse(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    number: str
    title: str
    court: str | None
    status: str
    value: Decimal | None
    started_at: date
    closed_at: date | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CaseHistoryResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    action: str
    description: str
    changed_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}