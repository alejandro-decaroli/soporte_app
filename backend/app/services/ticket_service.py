import secrets
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ticket import Ticket, TicketCategory, TicketComment, TicketStatus
from app.models.user import User, UserRole
from app.schemas.ticket import (
    TicketCategoryRead,
    TicketCommentRead,
    TicketCreate,
    TicketPublicTrackRead,
    TicketRead,
    TicketUpdate,
)


async def generate_unique_tracking_code(db: AsyncSession) -> str:
    """Genera un código de seguimiento no secuencial único (ej. TCK-4F8A21C9)."""
    for _ in range(10):
        code = f"TCK-{secrets.token_hex(4).upper()}"
        exists = await db.scalar(select(Ticket.id).where(Ticket.tracking_code == code))
        if exists is None:
            return code
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="No se pudo generar un código de seguimiento único.",
    )


def serialize_ticket(ticket: Ticket, include_internal_comments: bool = True) -> TicketRead:
    """Serializa un Ticket con sus relaciones cargadas."""
    comments = [
        TicketCommentRead.model_validate(c)
        for c in ticket.comments
        if include_internal_comments or not c.is_internal
    ]
    return TicketRead(
        id=ticket.id,
        tracking_code=ticket.tracking_code,
        title=ticket.title,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
        category=TicketCategoryRead.model_validate(ticket.category),
        requester_user_id=ticket.requester_user_id,
        requester_name=ticket.requester_name,
        requester_email=ticket.requester_email,
        requester_department=ticket.requester_department,
        assigned_to_id=ticket.assigned_to_id,
        assigned_to_name=ticket.assigned_to.full_name if ticket.assigned_to else None,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        approved_at=ticket.approved_at,
        fulfilled_at=ticket.fulfilled_at,
        comments=comments,
    )


def serialize_public_track(ticket: Ticket) -> TicketPublicTrackRead:
    """Serializa la vista pública de seguimiento omitiendo notas internas."""
    public_comments = [
        TicketCommentRead.model_validate(c)
        for c in ticket.comments
        if not c.is_internal
    ]
    return TicketPublicTrackRead(
        tracking_code=ticket.tracking_code,
        title=ticket.title,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
        category_name=ticket.category.name,
        requester_name=ticket.requester_name,
        requester_department=ticket.requester_department,
        created_at=ticket.created_at,
        approved_at=ticket.approved_at,
        fulfilled_at=ticket.fulfilled_at,
        comments=public_comments,
    )


async def load_ticket_with_relations(db: AsyncSession, ticket_id: int) -> Ticket | None:
    stmt = (
        select(Ticket)
        .options(
            selectinload(Ticket.category),
            selectinload(Ticket.assigned_to),
            selectinload(Ticket.comments),
        )
        .where(Ticket.id == ticket_id)
    )
    return await db.scalar(stmt)


async def create_ticket_service(
    db: AsyncSession,
    payload: TicketCreate,
    current_user: User | None,
) -> Ticket:
    """Valida reglas de perfil/categoría y crea un ticket en estado inicial pendiente."""
    category = await db.scalar(
        select(TicketCategory).where(
            TicketCategory.id == payload.category_id,
            TicketCategory.is_active.is_(True),
        )
    )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría de ticket no encontrada o inactiva.",
        )

    if category.requires_profile and current_user is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta categoría requiere iniciar sesión con tu perfil de empleado.",
        )

    if current_user is not None:
        requester_name = payload.requester_name or current_user.full_name
        requester_email = str(payload.requester_email or current_user.email)
        requester_department = payload.requester_department or current_user.department
        requester_user_id = current_user.id
    else:
        if not payload.requester_name or not payload.requester_email or not payload.requester_department:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Para tickets sin perfil debés completar nombre, email y sector.",
            )
        requester_name = payload.requester_name.strip()
        requester_email = str(payload.requester_email).lower()
        requester_department = payload.requester_department.strip()
        requester_user_id = None

    tracking_code = await generate_unique_tracking_code(db)
    ticket = Ticket(
        tracking_code=tracking_code,
        title=payload.title.strip(),
        description=payload.description.strip(),
        status=TicketStatus.PENDIENTE,
        priority=payload.priority,
        category_id=category.id,
        requester_user_id=requester_user_id,
        requester_name=requester_name,
        requester_email=requester_email,
        requester_department=requester_department,
    )
    db.add(ticket)
    await db.commit()

    loaded = await load_ticket_with_relations(db, ticket.id)
    assert loaded is not None
    return loaded


async def update_ticket_service(
    db: AsyncSession,
    ticket: Ticket,
    payload: TicketUpdate,
) -> Ticket:
    """Actualiza estado, prioridad o técnico asignado manteniendo timestamps coherentes."""
    now = datetime.now(UTC)

    if payload.priority is not None:
        ticket.priority = payload.priority

    if "assigned_to_id" in payload.model_fields_set:
        if payload.assigned_to_id is None:
            ticket.assigned_to_id = None
        else:
            assignee = await db.scalar(
                select(User).where(
                    User.id == payload.assigned_to_id,
                    User.is_active.is_(True),
                    User.role.in_([UserRole.IT_STAFF, UserRole.ADMIN]),
                )
            )
            if assignee is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El usuario asignado debe pertenecer al equipo de Sistemas y estar activo.",
                )
            ticket.assigned_to_id = assignee.id

    if payload.status is not None and payload.status != ticket.status:
        ticket.status = payload.status
        if payload.status == TicketStatus.PENDIENTE:
            ticket.approved_at = None
            ticket.fulfilled_at = None
        elif payload.status == TicketStatus.APROBADO:
            ticket.approved_at = ticket.approved_at or now
            ticket.fulfilled_at = None
        elif payload.status == TicketStatus.CUMPLIDO:
            ticket.approved_at = ticket.approved_at or now
            ticket.fulfilled_at = now

    ticket.updated_at = now
    await db.commit()
    loaded = await load_ticket_with_relations(db, ticket.id)
    assert loaded is not None
    return loaded


async def add_comment_service(
    db: AsyncSession,
    ticket: Ticket,
    body: str,
    is_internal: bool,
    current_user: User,
) -> TicketComment:
    """Agrega un comentario público o una nota interna de Sistemas al ticket."""
    if is_internal and current_user.role not in (UserRole.IT_STAFF, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el equipo de Sistemas puede crear notas internas.",
        )
    comment = TicketComment(
        ticket_id=ticket.id,
        author_user_id=current_user.id,
        author_name=current_user.full_name,
        body=body.strip(),
        is_internal=is_internal,
    )
    db.add(comment)
    ticket.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(comment)
    return comment
