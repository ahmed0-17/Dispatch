import base64
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_llm_client
from app.api.v1.workspaces import get_owned_workspace
from app.core.config import settings
from app.core.database import get_db
from app.domain.exceptions import ProviderError, ProviderRateLimitError, ProviderTimeoutError
from app.models import AuditLog, Ticket, User
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate
from app.schemas.triage import TicketTriageResult
from app.services.triage import classify_ticket


router = APIRouter(prefix="/tickets", tags=["Tickets"])


def encode_cursor(ticket: Ticket) -> str:
    raw = f"{ticket.created_at.isoformat()}|{ticket.id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        created, identifier = base64.urlsafe_b64decode(cursor.encode()).decode().split("|", 1)
        return datetime.fromisoformat(created), UUID(identifier)
    except Exception as exc:
        raise HTTPException(400, "Invalid pagination cursor") from exc


@router.post("", response_model=TicketResponse, status_code=201)
async def create_ticket(payload: TicketCreate, db: AsyncSession = Depends(get_db),
                        user: User = Depends(get_current_user)):
    await get_owned_workspace(payload.workspace_id, user, db)
    ticket = Ticket(organization_id=user.organization_id, **payload.model_dump())
    db.add(ticket)
    await db.flush()
    db.add(AuditLog(organization_id=user.organization_id, actor_user_id=user.id,
                    action="ticket.created", resource_type="ticket",
                    resource_id=str(ticket.id), details={"workspace_id": str(ticket.workspace_id)}))
    await db.commit()
    await db.refresh(ticket)
    return ticket


@router.get("", response_model=list[TicketResponse])
async def list_tickets(workspace_id: UUID, limit: int = Query(20, ge=1, le=100),
                       cursor: str | None = None, status_filter: str | None = Query(None, alias="status"),
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await get_owned_workspace(workspace_id, user, db)
    stmt = select(Ticket).where(Ticket.workspace_id == workspace_id,
                                Ticket.organization_id == user.organization_id)
    if status_filter:
        stmt = stmt.where(Ticket.status == status_filter)
    if cursor:
        created_at, ticket_id = decode_cursor(cursor)
        stmt = stmt.where(or_(Ticket.created_at < created_at,
                              and_(Ticket.created_at == created_at, Ticket.id < ticket_id)))
    result = await db.scalars(stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc()).limit(limit))
    return list(result.all())


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: UUID, db: AsyncSession = Depends(get_db),
                     user: User = Depends(get_current_user)):
    ticket = await db.scalar(select(Ticket).where(
        Ticket.id == ticket_id, Ticket.organization_id == user.organization_id))
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(ticket_id: UUID, payload: TicketUpdate,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = await db.scalar(select(Ticket).where(
        Ticket.id == ticket_id, Ticket.organization_id == user.organization_id))
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(ticket, key, value)
    db.add(AuditLog(organization_id=user.organization_id, actor_user_id=user.id,
                    action="ticket.updated", resource_type="ticket",
                    resource_id=str(ticket.id), details=payload.model_dump(exclude_unset=True)))
    await db.commit()
    await db.refresh(ticket)
    return ticket


@router.post("/{ticket_id}/triage", response_model=TicketTriageResult)
async def triage_ticket(
    ticket_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    llm_client=Depends(get_llm_client),
):
    ticket = await db.scalar(select(Ticket).where(
        Ticket.id == ticket_id,
        Ticket.organization_id == user.organization_id
    ))

    if ticket is None:
        raise HTTPException(404, "Ticket not found")

    try:
        result = await classify_ticket(
            llm_client,
            settings.GROQ_MODEL,
            ticket.subject,
            ticket.description,
        )

    except ProviderRateLimitError as exc:
        raise HTTPException(429, str(exc)) from exc

    except ProviderTimeoutError as exc:
        raise HTTPException(504, str(exc)) from exc

    except ProviderError as exc:
        raise HTTPException(503, str(exc)) from exc

    ticket.triage = result.model_dump()

    db.add(AuditLog(
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="ticket.triaged",
        resource_type="ticket",
        resource_id=str(ticket.id),
        details={"intent": result.intent},
    ))

    await db.commit()
    return result