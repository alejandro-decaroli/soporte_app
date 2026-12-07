import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import User
from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_login_with_seeded_admin_and_me(client: AsyncClient) -> None:
    res = await client.post(
        "/api/auth/login",
        json={
            "email": settings.initial_admin_email,
            "password": settings.initial_admin_password,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["email"] == settings.initial_admin_email
    assert data["user"]["role"] == "admin"

    me_res = await client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == settings.initial_admin_email


@pytest.mark.asyncio
async def test_role_based_access_on_users_endpoint(
    client: AsyncClient,
    db_session: AsyncSession,
    employee_user: User,
    it_user: User,
) -> None:
    admin_user = await db_session.scalar(select(User).where(User.email == settings.initial_admin_email))
    assert admin_user is not None

    # Sin sesión -> 401
    unauth = await client.get("/api/users")
    assert unauth.status_code == 401

    # Empleado común -> 403
    emp_res = await client.get("/api/users", headers=auth_headers_for(employee_user))
    assert emp_res.status_code == 403

    # Soporte TI puede listar usuarios, pero no crear nuevos (solo admin)
    it_list = await client.get("/api/users", headers=auth_headers_for(it_user))
    assert it_list.status_code == 200
    it_create = await client.post(
        "/api/users",
        headers=auth_headers_for(it_user),
        json={
            "email": "nuevo@empresa.local",
            "full_name": "Nuevo Usuario",
            "department": "Ventas",
            "role": "employee",
            "password": "Password123!",
        },
    )
    assert it_create.status_code == 403

    # Admin sí puede crear
    admin_create = await client.post(
        "/api/users",
        headers=auth_headers_for(admin_user),
        json={
            "email": "nuevo@empresa.local",
            "full_name": "Nuevo Usuario",
            "department": "Ventas",
            "role": "employee",
            "password": "Password123!",
        },
    )
    assert admin_create.status_code == 201
    assert admin_create.json()["email"] == "nuevo@empresa.local"
