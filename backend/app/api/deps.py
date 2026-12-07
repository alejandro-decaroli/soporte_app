from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User, UserRole


def _extract_token(
    cookie_token: str | None = Cookie(default=None, alias=settings.cookie_name),
    authorization: str | None = Header(default=None),
) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return cookie_token


async def get_optional_current_user(
    token: str | None = Depends(_extract_token),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Retorna el usuario autenticado si existe un token válido; de lo contrario None."""
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        return None

    user = await db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    return user


async def get_current_user(
    user: User | None = Depends(get_optional_current_user),
) -> User:
    """Exige que la petición esté autenticada con un perfil activo."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Debés iniciar sesión para realizar esta acción.",
        )
    return user


async def require_it_staff(user: User = Depends(get_current_user)) -> User:
    """Exige perfil de Sistemas o Administrador."""
    if user.role not in (UserRole.IT_STAFF, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido al equipo de Sistemas.",
        )
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """Exige perfil de Administrador."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido a administradores.",
        )
    return user
