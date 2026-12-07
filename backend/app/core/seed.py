from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models.ticket import TicketCategory
from app.models.user import User, UserRole

DEFAULT_CATEGORIES = [
    {
        "slug": "perifericos",
        "name": "Periféricos (Mouse, Auriculares, Teclado)",
        "description": "Solicitud o reemplazo de mouse, auriculares, teclados, cables o adaptadores simples.",
        "requires_profile": False,
    },
    {
        "slug": "soporte-general",
        "name": "Soporte Técnico General",
        "description": "Consultas rápidas, impresoras, problemas básicos de puesto de trabajo.",
        "requires_profile": False,
    },
    {
        "slug": "accesos-permisos",
        "name": "Accesos, VPN y Permisos",
        "description": "Habilitación de VPN, carpetas compartidas, accesos a sistemas internos.",
        "requires_profile": True,
    },
    {
        "slug": "software-licencias",
        "name": "Software y Licencias",
        "description": "Instalación de software autorizado o asignación de licencias corporativas.",
        "requires_profile": True,
    },
    {
        "slug": "equipamiento",
        "name": "Equipamiento / Hardware Principal",
        "description": "Solicitud o cambio de notebook, monitor, estación de trabajo o hardware crítico.",
        "requires_profile": True,
    },
]


async def seed_initial_data(db: AsyncSession) -> None:
    """Crea categorías base y el usuario administrador inicial si la base está vacía."""
    existing_slugs_result = await db.execute(select(TicketCategory.slug))
    existing_slugs = set(existing_slugs_result.scalars().all())

    for cat in DEFAULT_CATEGORIES:
        if cat["slug"] not in existing_slugs:
            db.add(TicketCategory(**cat))

    first_user = await db.scalar(select(User.id).limit(1))
    if first_user is None:
        db.add(
            User(
                email=settings.initial_admin_email.lower(),
                full_name=settings.initial_admin_name,
                department="Sistemas",
                role=UserRole.ADMIN,
                password_hash=hash_password(settings.initial_admin_password),
                is_active=True,
            )
        )

    await db.commit()
