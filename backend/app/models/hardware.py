import enum
from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Enum as SQLEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class HardwareStatus(str, enum.Enum):
    """Estado operativo de una pieza de hardware en el inventario."""

    DISPONIBLE = "disponible"
    PRESTADO = "prestado"
    MANTENIMIENTO = "mantenimiento"
    BAJA = "baja"


def utc_now() -> datetime:
    return datetime.now(UTC)


class HardwareItem(Base):
    """Pieza de hardware inventariada para préstamos y seguimiento."""

    __tablename__ = "hardware_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asset_tag: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    serial_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[HardwareStatus] = mapped_column(
        SQLEnum(HardwareStatus, values_callable=lambda x: [e.value for e in x], native_enum=False, length=20),
        nullable=False,
        default=HardwareStatus.DISPONIBLE,
        index=True,
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    loans: Mapped[list["HardwareLoan"]] = relationship(
        back_populates="hardware_item",
        order_by="HardwareLoan.loaned_at.desc()",
    )


class HardwareLoan(Base):
    """Registro de préstamo y devolución de una pieza de hardware."""

    __tablename__ = "hardware_loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hardware_item_id: Mapped[int] = mapped_column(ForeignKey("hardware_items.id"), nullable=False, index=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), nullable=True, index=True)
    borrower_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    borrower_name: Mapped[str] = mapped_column(String(150), nullable=False)
    borrower_department: Mapped[str] = mapped_column(String(120), nullable=False)
    issued_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    loaned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expected_return_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    returned_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    return_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    hardware_item: Mapped["HardwareItem"] = relationship(back_populates="loans")
    ticket = relationship("Ticket", foreign_keys=[ticket_id])
    borrower_user = relationship("User", foreign_keys=[borrower_user_id])
    issued_by = relationship("User", foreign_keys=[issued_by_id])
    returned_by = relationship("User", foreign_keys=[returned_by_id])
