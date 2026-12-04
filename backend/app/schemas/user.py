import uuid

from pydantic import BaseModel

from app.schemas.professional_registration import ProfessionalRegistrationResponse


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    is_active: bool
    membership_id: uuid.UUID
    role_id: uuid.UUID
    role_name: str
    professional_registrations: list[ProfessionalRegistrationResponse] = []

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    name: str | None = None
    role_id: uuid.UUID | None = None
    is_active: bool | None = None