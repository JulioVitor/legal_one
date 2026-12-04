# backend/app/schemas/role.py
import uuid

from pydantic import BaseModel


class PermissionResponse(BaseModel):
    id: uuid.UUID
    code: str
    description: str | None = None

    model_config = {"from_attributes": True}


class RoleResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None = None
    organization_id: uuid.UUID | None = None
    permissions: list[PermissionResponse] = []

    model_config = {"from_attributes": True}