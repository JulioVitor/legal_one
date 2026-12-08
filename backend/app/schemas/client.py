import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator
from typing import Literal

from app.schemas.professional_registration import UF  # reutiliza o Literal de UF


class AddressSchema(BaseModel):
    street: str
    number: str
    complement: str | None = None
    neighborhood: str
    city: str
    state: UF
    zip_code: str


class ClientCreate(BaseModel):
    type: Literal["PF", "PJ"]
    name: str
    trade_name: str | None = None
    document: str  # CPF ou CNPJ (só dígitos)
    email: EmailStr | None = None
    phone: str | None = None
    address: AddressSchema | None = None
    notes: str | None = None

    @field_validator("document")
    @classmethod
    def validate_document(cls, v: str, info) -> str:
        digits = "".join(c for c in v if c.isdigit())
        if info.data.get("type") == "PF" and len(digits) != 11:
            raise ValueError("CPF deve ter 11 dígitos.")
        if info.data.get("type") == "PJ" and len(digits) != 14:
            raise ValueError("CNPJ deve ter 14 dígitos.")
        return digits


class ClientUpdate(BaseModel):
    name: str | None = None
    trade_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: AddressSchema | None = None
    notes: str | None = None
    status: Literal["active", "inactive"] | None = None


class ClientResponse(BaseModel):
    id: uuid.UUID
    type: str
    name: str
    trade_name: str | None
    document: str  # descriptografado
    email: str | None
    phone: str | None
    address: dict | None
    notes: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}