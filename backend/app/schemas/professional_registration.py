import uuid
from typing import Literal

from pydantic import BaseModel, field_validator

UF = Literal[
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO",
    "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
    "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]


class ProfessionalRegistrationCreate(BaseModel):
    type: Literal["OAB"] = "OAB"
    number: str
    state: UF
    is_primary: bool = False

    @field_validator("number")
    @classmethod
    def validate_number(cls, v: str) -> str:
        v = v.strip()
        if not v.isdigit() or len(v) < 3 or len(v) > 6:
            raise ValueError("Número OAB deve ter entre 3 e 6 dígitos.")
        return v


class ProfessionalRegistrationUpdate(BaseModel):
    number: str | None = None
    state: UF | None = None
    is_primary: bool | None = None
    status: Literal["active", "inactive"] | None = None


class ProfessionalRegistrationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    type: str
    number: str
    state: str
    is_primary: bool
    status: str

    model_config = {"from_attributes": True}