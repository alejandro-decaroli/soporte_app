from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_it_staff
from app.core.database import get_db
from app.models.hardware import HardwareItem, HardwareLoan, HardwareStatus
from app.models.user import User
from app.schemas.hardware import (
    HardwareItemCreate,
    HardwareItemRead,
    HardwareItemUpdate,
    HardwareLoanCreate,
    HardwareLoanRead,
    HardwareLoanReturn,
)
from app.services.hardware_service import (
    create_loan_service,
    return_loan_service,
    serialize_loan,
)

router = APIRouter(prefix="/hardware", tags=["hardware"])


@router.get("/items", response_model=list[HardwareItemRead])
async def list_hardware_items(
    status_filter: HardwareStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> list[HardwareItemRead]:
    stmt = select(HardwareItem).order_by(HardwareItem.asset_tag.asc())
    if status_filter is not None:
        stmt = stmt.where(HardwareItem.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                HardwareItem.asset_tag.ilike(term),
                HardwareItem.name.ilike(term),
                HardwareItem.category.ilike(term),
                HardwareItem.serial_number.ilike(term),
            )
        )
    result = await db.execute(stmt)
    return [HardwareItemRead.model_validate(item) for item in result.scalars().all()]


@router.post("/items", response_model=HardwareItemRead, status_code=status.HTTP_201_CREATED)
async def create_hardware_item(
    payload: HardwareItemCreate,
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> HardwareItemRead:
    tag = payload.asset_tag.strip().upper()
    existing = await db.scalar(select(HardwareItem.id).where(HardwareItem.asset_tag == tag))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una pieza registrada con la etiqueta '{tag}'.",
        )

    item = HardwareItem(
        asset_tag=tag,
        name=payload.name.strip(),
        category=payload.category.strip(),
        serial_number=payload.serial_number.strip() if payload.serial_number else None,
        status=HardwareStatus.DISPONIBLE,
        notes=payload.notes.strip(),
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return HardwareItemRead.model_validate(item)


@router.patch("/items/{item_id}", response_model=HardwareItemRead)
async def update_hardware_item(
    item_id: int,
    payload: HardwareItemUpdate,
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> HardwareItemRead:
    item = await db.scalar(select(HardwareItem).where(HardwareItem.id == item_id))
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pieza de hardware no encontrada.")

    if payload.status is not None:
        if item.status == HardwareStatus.PRESTADO and payload.status != HardwareStatus.PRESTADO:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La pieza tiene un préstamo activo; registrá primero la devolución.",
            )
        if item.status != HardwareStatus.PRESTADO and payload.status == HardwareStatus.PRESTADO:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Para marcar una pieza como prestada debés registrar un préstamo.",
            )
        item.status = payload.status

    if payload.name is not None:
        item.name = payload.name.strip()
    if payload.category is not None:
        item.category = payload.category.strip()
    if "serial_number" in payload.model_fields_set:
        item.serial_number = payload.serial_number.strip() if payload.serial_number else None
    if payload.notes is not None:
        item.notes = payload.notes.strip()

    await db.commit()
    await db.refresh(item)
    return HardwareItemRead.model_validate(item)


@router.get("/loans", response_model=list[HardwareLoanRead])
async def list_hardware_loans(
    active_only: bool | None = Query(default=None),
    ticket_id: int | None = Query(default=None),
    search: str | None = Query(default=None),
    _: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> list[HardwareLoanRead]:
    stmt = (
        select(HardwareLoan)
        .join(HardwareLoan.hardware_item)
        .options(
            selectinload(HardwareLoan.hardware_item),
            selectinload(HardwareLoan.ticket),
            selectinload(HardwareLoan.issued_by),
            selectinload(HardwareLoan.returned_by),
        )
        .order_by(HardwareLoan.loaned_at.desc())
    )

    if active_only is True:
        stmt = stmt.where(HardwareLoan.returned_at.is_(None))
    elif active_only is False:
        stmt = stmt.where(HardwareLoan.returned_at.is_not(None))

    if ticket_id is not None:
        stmt = stmt.where(HardwareLoan.ticket_id == ticket_id)

    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                HardwareLoan.borrower_name.ilike(term),
                HardwareLoan.borrower_department.ilike(term),
                HardwareItem.asset_tag.ilike(term),
                HardwareItem.name.ilike(term),
            )
        )

    result = await db.execute(stmt)
    return [serialize_loan(loan) for loan in result.scalars().all()]


@router.post("/loans", response_model=HardwareLoanRead, status_code=status.HTTP_201_CREATED)
async def create_hardware_loan(
    payload: HardwareLoanCreate,
    current_user: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> HardwareLoanRead:
    loan = await create_loan_service(db, payload, current_user)
    return serialize_loan(loan)


@router.post("/loans/{loan_id}/return", response_model=HardwareLoanRead)
async def return_hardware_loan(
    loan_id: int,
    payload: HardwareLoanReturn,
    current_user: User = Depends(require_it_staff),
    db: AsyncSession = Depends(get_db),
) -> HardwareLoanRead:
    loan = await return_loan_service(db, loan_id, payload, current_user)
    return serialize_loan(loan)
