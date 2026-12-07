import enum
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Enum as SQLEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TicketStatus(str, enum.Enum):
    """Estados permitidos en el ciclo de vida de un ticket."""

    PENDIENTE = "pendiente"
    APROBADO = "aprobado"
    CUMPLIDO = "cumplido"


class TicketPriority(str, enum.Enum):
    """Niveles de prioridad de un ticket."""

    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"


def utc_now() -> datetime:
    return datetime.now(UTC)


class TicketCategory(Base):
    """Categorías de tickets; define si requieren perfil autenticado."""

    __tablename__ = "ticket_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    requires_profile: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    tickets: Mapped[list["Ticket"]] = relationship(back_populates="category")


class Ticket(Base):
    """Ticket de soporte técnico levantado por un empleado con o sin perfil."""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tracking_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        SQLEnum(TicketStatus, values_callable=lambda x: [e.value for e in x], native_enum=False, length=20),
        nullable=False,
        default=TicketStatus.PENDIENTE,
        index=True,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        SQLEnum(TicketPriority, values_callable=lambda x: [e.value for e in x], native_enum=False, length=20),
        nullable=False,
        default=TicketPriority.MEDIA,
    )

    category_id: Mapped[int] = mapped_column(ForeignKey("ticket_categories.id"), nullable=False, index=True)
    requester_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    requester_name: Mapped[str] = mapped_column(String(150), nullable=False)
    requester_email: Mapped[str] = mapped_column(String(255), nullable=False)
    requester_department: Mapped[str] = mapped_column(String(120), nullable=False)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fulfilled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    category: Mapped["TicketCategory"] = relationship(back_populates="tickets")
    requester_user = relationship("User", foreign_keys=[requester_user_id])
    assigned_to = relationship("User", foreign_keys=[assigned_to_id])
    comments: Mapped[list["TicketComment"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketComment.created_at.asc()",
    )


class TicketComment(Base):
    """Comentarios públicos (seguimiento) o notas internas de Sistemas en un ticket."""

    __tablename__ = "ticket_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    author_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    author_name: Mapped[str] = mapped_column(String(150), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    ticket: Mapped["Ticket"] = relationship(back_populates="comments")
    author_user = relationship("User", foreign_keys=[author_user_id])
