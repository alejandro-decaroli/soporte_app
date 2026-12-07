from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_optional_current_user, require_it_staff
from app.core.database import get_db
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.schemas.ticket import (
    TicketCommentCreate,
    TicketCommentRead,
    TicketCreate,
    TicketPublicTrackRead,
    TicketRead,
    TicketUpdate,
)
from app.services.ticket_service import (
    add_comment_service,
    create_ticket_service,
    load_ticket_with_relations,
    serialize_public_track,
    serialize_ticket,
    update_ticket_service,
)

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    payload: TicketCreate,
    current_user: User | None = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> TicketRead:
    ticket = await create_ticket_service(db, payload, current_user)
    return serialize_ticket(ticket, include_internal_comments=False)


@router.get("/track/{tracking_code}", response_model=TicketPublicTrackRead)
async def track_ticket(
    tracking_code: str,
    db: AsyncSession = Depends(get_db),
) -> TicketPublicTrackRead:
    normalized = tracking_code.strip().upper()
    stmt = (
        select(Ticket)
        .options(
            selectinload(Ticket.category),
            selectinload(Ticket.comments),
        )
        .where(Ticket.tracking_code == normalized)
    )
    ticket = await db.scalar(stmt)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No encontramos ningún ticket con ese código de seguimiento.",
        )
    return serialize_public_track(ticket)


@router.get("/mine", response_model=list[TicketRead])
async def list_my_tickets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TicketRead]:
    stmt = (
        select(Ticket)
        .options(
            selectinload(Ticket.category),
            selectinload(Ticket.assigned_to),
            selectinload(Ticket.comments),
        )
        .where(Ticket.requester_user_id == current_user.id)
        .order_by(Ticket.created_at.desc())
    )
    result = await db.execute(stmt)
    is_staff = current_user.role in (UserRole.IT_STAFF, UserRole.ADMIN)
    return [serialize_ticket(t, include_internal_comments=is_staff) for t in result.scalars().all()]


@router.get("", response_model=list[TicketRead])
async def list_all_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    category_id: int | None = Query(default=None),
    assigned_to_id: int | None = Query(default=None),
    search: str | None = Query(default=None),
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> list[TicketRead]:
    stmt = (
        select(Ticket)
        .options(
            selectinload(Ticket.category),
            selectinload(Ticket.assigned_to),
            selectinload(Ticket.comments),
        )
        .order_by(Ticket.created_at.desc())
    )

    if status_filter is not None:
        stmt = stmt.where(Ticket.status == status_filter)
    if category_id is not None:
        stmt = stmt.where(Ticket.category_id == category_id)
    if assigned_to_id is not None:
        stmt = stmt.where(Ticket.assigned_to_id == assigned_to_id)
    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Ticket.tracking_code.ilike(term),
                Ticket.title.ilike(term),
                Ticket.requester_name.ilike(term),
                Ticket.requester_email.ilike(term),
                Ticket.requester_department.ilike(term),
            )
        )

    result = await db.execute(stmt)
    return [serialize_ticket(t, include_internal_comments=True) for t in result.scalars().all()]


@router.get("/{ticket_id}", response_model=TicketRead)
async def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TicketRead:
    ticket = await load_ticket_with_relations(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado.")

    is_staff = current_user.role in (UserRole.IT_STAFF, UserRole.ADMIN)
    if not is_staff and ticket.requester_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tenés permiso para ver este ticket.",
        )

    return serialize_ticket(ticket, include_internal_comments=is_staff)


@router.patch("/{ticket_id}", response_model=TicketRead)
async def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> TicketRead:
    ticket = await load_ticket_with_relations(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado.")
    updated = await update_ticket_service(db, ticket, payload)
    return serialize_ticket(updated, include_internal_comments=True)


@router.post("/{ticket_id}/comments", response_model=TicketCommentRead, status_code=status.HTTP_201_CREATED)
async def add_ticket_comment(
    ticket_id: int,
    payload: TicketCommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TicketCommentRead:
    ticket = await load_ticket_with_relations(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket no encontrado.")

    is_staff = current_user.role in (UserRole.IT_STAFF, UserRole.ADMIN)
    if not is_staff and ticket.requester_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No podés comentar en este ticket.",
        )

    comment = await add_comment_service(db, ticket, payload.body, payload.is_internal, current_user)
    return TicketCommentRead.model_validate(comment)
