import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import TicketCategory
from app.models.user import User
from tests.conftest import auth_headers_for


@pytest.mark.asyncio
async def test_hardware_loan_and_return_flow(
    client: AsyncClient,
    db_session: AsyncSession,
    it_user: User,
) -> None:
    headers = auth_headers_for(it_user)

    # Crear pieza en catálogo
    item_res = await client.post(
        "/api/hardware/items",
        headers=headers,
        json={
            "asset_tag": "hw-001",
            "name": "Auricular Jabra Evolve2",
            "category": "Auricular",
            "serial_number": "SN-998877",
        },
    )
    assert item_res.status_code == 201
    item = item_res.json()
    assert item["asset_tag"] == "HW-001"
    assert item["status"] == "disponible"

    # Crear ticket vinculado
    cat = await db_session.scalar(select(TicketCategory).where(TicketCategory.slug == "perifericos"))
    assert cat is not None
    ticket_res = await client.post(
        "/api/tickets",
        json={
            "category_id": cat.id,
            "title": "Préstamo de auricular",
            "description": "Necesito auricular por 1 semana.",
            "requester_name": "Pedro Díaz",
            "requester_email": "pdiaz@empresa.local",
            "requester_department": "RRHH",
        },
    )
    ticket_id = ticket_res.json()["id"]

    # Registrar préstamo
    loan_res = await client.post(
        "/api/hardware/loans",
        headers=headers,
        json={
            "hardware_item_id": item["id"],
            "ticket_id": ticket_id,
            "expected_return_at": "2026-12-20",
        },
    )
    assert loan_res.status_code == 201
    loan = loan_res.json()
    assert loan["borrower_name"] == "Pedro Díaz"
    assert loan["is_returned"] is False

    # No se puede prestar dos veces la misma pieza
    dup_loan = await client.post(
        "/api/hardware/loans",
        headers=headers,
        json={
            "hardware_item_id": item["id"],
            "borrower_name": "Otro Empleado",
            "borrower_department": "IT",
        },
    )
    assert dup_loan.status_code == 409

    # Listar préstamos activos
    active_res = await client.get("/api/hardware/loans?active_only=true", headers=headers)
    assert active_res.status_code == 200
    assert len(active_res.json()) == 1

    # Registrar devolución
    ret_res = await client.post(
        f"/api/hardware/loans/{loan['id']}/return",
        headers=headers,
        json={"return_notes": "Devuelto en perfecto estado", "next_item_status": "disponible"},
    )
    assert ret_res.status_code == 200
    assert ret_res.json()["is_returned"] is True

    # Verificar que ya no figura en activos y el ítem volvió a disponible
    active_after = await client.get("/api/hardware/loans?active_only=true", headers=headers)
    assert active_after.status_code == 200
    assert len(active_after.json()) == 0

    items_res = await client.get("/api/hardware/items", headers=headers)
    assert items_res.json()[0]["status"] == "disponible"
