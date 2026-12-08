import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class InteractionCreate(BaseModel):
    type: Literal["call", "email", "meeting", "whatsapp", "other"]
    subject: str
    notes: str | None = None
    occurred_at: datetime


class InteractionResponse(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    type: str
    subject: str
    notes: str | None
    occurred_at: datetime
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}