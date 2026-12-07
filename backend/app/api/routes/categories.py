from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.database import get_db
from app.models.ticket import TicketCategory
from app.models.user import User
from app.schemas.ticket import TicketCategoryCreate, TicketCategoryRead

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[TicketCategoryRead])
async def list_categories(db: AsyncSession = Depends(get_db)) -> list[TicketCategoryRead]:
    stmt = (
        select(TicketCategory)
        .where(TicketCategory.is_active.is_(True))
        .order_by(TicketCategory.requires_profile.asc(), TicketCategory.id.asc())
    )
    result = await db.execute(stmt)
    return [TicketCategoryRead.model_validate(c) for c in result.scalars().all()]


@router.post("", response_model=TicketCategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: TicketCategoryCreate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> TicketCategoryRead:
    existing = await db.scalar(select(TicketCategory.id).where(TicketCategory.slug == payload.slug))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese slug.",
        )
    category = TicketCategory(
        slug=payload.slug,
        name=payload.name.strip(),
        description=payload.description.strip(),
        requires_profile=payload.requires_profile,
        is_active=True,
    )
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return TicketCategoryRead.model_validate(category)
