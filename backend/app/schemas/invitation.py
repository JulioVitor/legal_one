import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class InvitationCreate(BaseModel):
    email: EmailStr
    role_id: uuid.UUID


class InvitationResponse(BaseModel):
    id: uuid.UUID
    email: str
    role_id: uuid.UUID
    status: str
    expires_at: datetime
    created_at: datetime
    invite_url: str | None = None

    model_config = {"from_attributes": True}


class InvitationAccept(BaseModel):
    token: uuid.UUID
    name: str
    password: str


class InvitationAcceptResponse(BaseModel):
    message: str
    email: str
    organization_name: str