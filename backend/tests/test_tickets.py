import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import TicketCategory
from app.models.user import User
from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_anonymous_ticket_allowed_for_public_category_and_blocked_for_protected(
    client: AsyncClient,
    db_session: AsyncSession,
    employee_user: User,
) -> None:
    public_cat = await db_session.scalar(select(TicketCategory).where(TicketCategory.slug == "perifericos"))
    protected_cat = await db_session.scalar(select(TicketCategory).where(TicketCategory.slug == "accesos-permisos"))
    assert public_cat is not None and protected_cat is not None

    # Anónimo en categoría pública -> 201 con código de seguimiento
    res_pub = await client.post(
        "/api/tickets",
        json={
            "category_id": public_cat.id,
            "title": "Necesito mouse nuevo",
            "description": "El click izquierdo dejó de responder en mi puesto.",
            "requester_name": "Juan López",
            "requester_email": "jlopez@empresa.local",
            "requester_department": "Operaciones",
        },
    )
    assert res_pub.status_code == 201
    ticket = res_pub.json()
    assert ticket["status"] == "pendiente"
    assert ticket["tracking_code"].startswith("TCK-")

    # Anónimo en categoría protegida -> 403
    res_priv_anon = await client.post(
        "/api/tickets",
        json={
            "category_id": protected_cat.id,
            "title": "Acceso a VPN",
            "description": "Necesito acceso remoto para guardias.",
            "requester_name": "Juan López",
            "requester_email": "jlopez@empresa.local",
            "requester_department": "Operaciones",
        },
    )
    assert res_priv_anon.status_code == 403

    # Con perfil autenticado en categoría protegida -> 201
    res_priv_auth = await client.post(
        "/api/tickets",
        headers=auth_headers_for(employee_user),
        json={
            "category_id": protected_cat.id,
            "title": "Acceso a VPN",
            "description": "Necesito acceso remoto para cierre contable.",
        },
    )
    assert res_priv_auth.status_code == 201
    assert res_priv_auth.json()["requester_user_id"] == employee_user.id


@pytest.mark.asyncio
async def test_ticket_lifecycle_and_public_tracking_hides_internal_notes(
    client: AsyncClient,
    db_session: AsyncSession,
    it_user: User,
) -> None:
    public_cat = await db_session.scalar(select(TicketCategory).where(TicketCategory.slug == "perifericos"))
    assert public_cat is not None

    create_res = await client.post(
        "/api/tickets",
        json={
            "category_id": public_cat.id,
            "title": "Auriculares con micrófono",
            "description": "Para reuniones con clientes.",
            "requester_name": "Laura Gómez",
            "requester_email": "lgomez@empresa.local",
            "requester_department": "Comercial",
        },
    )
    assert create_res.status_code == 201
    ticket_id = create_res.json()["id"]
    tracking_code = create_res.json()["tracking_code"]

    # Soporte aprueba y luego cumple
    approve_res = await client.patch(
        f"/api/tickets/{ticket_id}",
        headers=auth_headers_for(it_user),
        json={"status": "aprobado", "assigned_to_id": it_user.id},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "aprobado"
    assert approve_res.json()["approved_at"] is not None

    # Comentario público + nota interna
    await client.post(
        f"/api/tickets/{ticket_id}/comments",
        headers=auth_headers_for(it_user),
        json={"body": "Ya preparamos tus auriculares en Sistemas.", "is_internal": False},
    )
    await client.post(
        f"/api/tickets/{ticket_id}/comments",
        headers=auth_headers_for(it_user),
        json={"body": "Nota interna: entregar modelo HW-002.", "is_internal": True},
    )

    fulfill_res = await client.patch(
        f"/api/tickets/{ticket_id}",
        headers=auth_headers_for(it_user),
        json={"status": "cumplido"},
    )
    assert fulfill_res.status_code == 200
    assert fulfill_res.json()["status"] == "cumplido"
    assert fulfill_res.json()["fulfilled_at"] is not None

    # Seguimiento público solo ve el comentario público
    track_res = await client.get(f"/api/tickets/track/{tracking_code.lower()}")
    assert track_res.status_code == 200
    track_data = track_res.json()
    assert track_data["status"] == "cumplido"
    assert len(track_data["comments"]) == 1
    assert "preparamos tus auriculares" in track_data["comments"][0]["body"]
