import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.crypto import decrypt_document, encrypt_document, hash_document
from app.core.database import get_db
from app.core.rbac import require_permission
from app.models.client import Client
from app.models.interaction import Interaction
from app.schemas.client import ClientCreate, ClientResponse, ClientUpdate
from app.schemas.interaction import InteractionCreate, InteractionResponse

router = APIRouter(prefix="/clients", tags=["clients"])


def _to_response(client: Client) -> ClientResponse:
    return ClientResponse(
        id=client.id,
        type=client.type,
        name=client.name,
        trade_name=client.trade_name,
        document=decrypt_document(client.document_encrypted),
        email=client.email,
        phone=client.phone,
        address=client.address,
        notes=client.notes,
        status=client.status,
        created_at=client.created_at,
    )


@router.get("", response_model=list[ClientResponse])
async def list_clients(
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:read")),
    db: AsyncSession = Depends(get_db),
) -> list[ClientResponse]:
    clients = (
        await db.execute(
            select(Client).where(Client.organization_id == current.organization_id).order_by(Client.name)
        )
    ).scalars().all()
    return [_to_response(c) for c in clients]


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:read")),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    client = (
        await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(404, "Cliente não encontrado.")
    return _to_response(client)


@router.post("", response_model=ClientResponse, status_code=201)
async def create_client(
    payload: ClientCreate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:write")),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    doc_hash = hash_document(payload.document)
    existing = (
        await db.execute(
            select(Client).where(
                Client.organization_id == current.organization_id,
                Client.document_hash == doc_hash,
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(409, "Cliente com este documento já cadastrado.")

    client = Client(
        organization_id=current.organization_id,
        type=payload.type,
        name=payload.name,
        trade_name=payload.trade_name,
        document_encrypted=encrypt_document(payload.document),
        document_hash=doc_hash,
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        address=payload.address.model_dump() if payload.address else None,
        notes=payload.notes,
        status="active",
    )
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return _to_response(client)


@router.patch("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: uuid.UUID,
    payload: ClientUpdate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:write")),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    client = (
        await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(404, "Cliente não encontrado.")

    for field in ("name", "trade_name", "email", "phone", "notes", "status"):
        value = getattr(payload, field)
        if value is not None:
            setattr(client, field, str(value) if field == "email" else value)

    if payload.address is not None:
        client.address = payload.address.model_dump()

    await db.commit()
    await db.refresh(client)
    return _to_response(client)


@router.delete("/{client_id}", status_code=204)
async def delete_client(
    client_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:delete")),
    db: AsyncSession = Depends(get_db),
) -> None:
    client = (
        await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(404, "Cliente não encontrado.")
    # Soft delete: status inactive
    client.status = "inactive"
    await db.commit()
    
    
@router.get("/{client_id}/interactions", response_model=list[InteractionResponse])
async def list_interactions(
    client_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:read")),
    db: AsyncSession = Depends(get_db),
) -> list[InteractionResponse]:
    # Verifica se o cliente é da org
    client = (
        await db.execute(
            select(Client.id).where(
                Client.id == client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(404, "Cliente não encontrado.")

    interactions = (
        await db.execute(
            select(Interaction).where(Interaction.client_id == client_id).order_by(Interaction.occurred_at.desc())
        )
    ).scalars().all()
    return [InteractionResponse.model_validate(i) for i in interactions]


@router.post("/{client_id}/interactions", response_model=InteractionResponse, status_code=201)
async def create_interaction(
    client_id: uuid.UUID,
    payload: InteractionCreate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("clients:write")),
    db: AsyncSession = Depends(get_db),
) -> InteractionResponse:
    client = (
        await db.execute(
            select(Client.id).where(
                Client.id == client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(404, "Cliente não encontrado.")

    interaction = Interaction(
        organization_id=current.organization_id,
        client_id=client_id,
        type=payload.type,
        subject=payload.subject,
        notes=payload.notes,
        occurred_at=payload.occurred_at,
        created_by=current.user_id,
    )
    db.add(interaction)
    await db.commit()
    await db.refresh(interaction)
    return InteractionResponse.model_validate(interaction)