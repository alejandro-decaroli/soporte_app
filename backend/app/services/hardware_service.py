from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.hardware import HardwareItem, HardwareLoan, HardwareStatus
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.hardware import HardwareLoanCreate, HardwareLoanRead, HardwareLoanReturn


def serialize_loan(loan: HardwareLoan) -> HardwareLoanRead:
    """Serializa un préstamo de hardware con datos de la pieza, ticket y responsables."""
    return HardwareLoanRead(
        id=loan.id,
        hardware_item_id=loan.hardware_item_id,
        hardware_asset_tag=loan.hardware_item.asset_tag,
        hardware_name=loan.hardware_item.name,
        hardware_category=loan.hardware_item.category,
        ticket_id=loan.ticket_id,
        ticket_tracking_code=loan.ticket.tracking_code if loan.ticket else None,
        borrower_user_id=loan.borrower_user_id,
        borrower_name=loan.borrower_name,
        borrower_department=loan.borrower_department,
        issued_by_id=loan.issued_by_id,
        issued_by_name=loan.issued_by.full_name,
        loaned_at=loan.loaned_at,
        expected_return_at=loan.expected_return_at,
        returned_at=loan.returned_at,
        returned_by_id=loan.returned_by_id,
        returned_by_name=loan.returned_by.full_name if loan.returned_by else None,
        return_notes=loan.return_notes,
        is_returned=loan.returned_at is not None,
    )


async def load_loan_with_relations(db: AsyncSession, loan_id: int) -> HardwareLoan | None:
    stmt = (
        select(HardwareLoan)
        .options(
            selectinload(HardwareLoan.hardware_item),
            selectinload(HardwareLoan.ticket),
            selectinload(HardwareLoan.issued_by),
            selectinload(HardwareLoan.returned_by),
        )
        .where(HardwareLoan.id == loan_id)
    )
    return await db.scalar(stmt)


async def create_loan_service(
    db: AsyncSession,
    payload: HardwareLoanCreate,
    issued_by: User,
) -> HardwareLoan:
    """Registra un préstamo de hardware verificando disponibilidad de la pieza."""
    item = await db.scalar(
        select(HardwareItem)
        .where(HardwareItem.id == payload.hardware_item_id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pieza de hardware no encontrada.",
        )
    if item.status != HardwareStatus.DISPONIBLE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La pieza '{item.asset_tag}' no está disponible (estado actual: {item.status.value}).",
        )

    ticket: Ticket | None = None
    if payload.ticket_id is not None:
        ticket = await db.scalar(select(Ticket).where(Ticket.id == payload.ticket_id))
        if ticket is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket asociado no encontrado.",
            )

    borrower_user: User | None = None
    if payload.borrower_user_id is not None:
        borrower_user = await db.scalar(select(User).where(User.id == payload.borrower_user_id))
        if borrower_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario destinatario no encontrado.",
            )

    borrower_name = (
        payload.borrower_name
        or (borrower_user.full_name if borrower_user else None)
        or (ticket.requester_name if ticket else None)
    )
    borrower_department = (
        payload.borrower_department
        or (borrower_user.department if borrower_user else None)
        or (ticket.requester_department if ticket else None)
    )

    if not borrower_name or not borrower_department:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debés indicar el nombre y sector de quien recibe el hardware.",
        )

    loan = HardwareLoan(
        hardware_item_id=item.id,
        ticket_id=ticket.id if ticket else None,
        borrower_user_id=borrower_user.id if borrower_user else (ticket.requester_user_id if ticket else None),
        borrower_name=borrower_name.strip(),
        borrower_department=borrower_department.strip(),
        issued_by_id=issued_by.id,
        expected_return_at=payload.expected_return_at,
    )
    item.status = HardwareStatus.PRESTADO
    db.add(loan)
    await db.commit()

    loaded = await load_loan_with_relations(db, loan.id)
    assert loaded is not None
    return loaded


async def return_loan_service(
    db: AsyncSession,
    loan_id: int,
    payload: HardwareLoanReturn,
    returned_by: User,
) -> HardwareLoan:
    """Registra la devolución de una pieza prestada y actualiza su estado en inventario."""
    if payload.next_item_status not in (HardwareStatus.DISPONIBLE, HardwareStatus.MANTENIMIENTO, HardwareStatus.BAJA):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Al devolver una pieza solo puede pasar a disponible, mantenimiento o baja.",
        )

    loan = await db.scalar(
        select(HardwareLoan)
        .options(selectinload(HardwareLoan.hardware_item))
        .where(HardwareLoan.id == loan_id)
        .with_for_update()
    )
    if loan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registro de préstamo no encontrado.",
        )
    if loan.returned_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este préstamo ya fue marcado como devuelto.",
        )

    loan.returned_at = datetime.now(UTC)
    loan.returned_by_id = returned_by.id
    loan.return_notes = payload.return_notes.strip()
    loan.hardware_item.status = payload.next_item_status

    await db.commit()
    loaded = await load_loan_with_relations(db, loan.id)
    assert loaded is not None
    return loaded
