from datetime import datetime

from pydantic import BaseModel, Field

from app.models.ticket import TicketPriority, TicketStatus
from app.schemas.common import LocalEmail


class TicketCategoryRead(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    requires_profile: bool
    is_active: bool

    model_config = {"from_attributes": True}


class TicketCategoryCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=300)
    requires_profile: bool = False


class TicketCommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    is_internal: bool = False


class TicketCommentRead(BaseModel):
    id: int
    author_user_id: int | None
    author_name: str
    body: str
    is_internal: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TicketCreate(BaseModel):
    category_id: int
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=4000)
    priority: TicketPriority = TicketPriority.MEDIA
    requester_name: str | None = Field(default=None, min_length=2, max_length=150)
    requester_email: LocalEmail | None = None
    requester_department: str | None = Field(default=None, min_length=1, max_length=120)


class TicketUpdate(BaseModel):
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assigned_to_id: int | None = None


class TicketRead(BaseModel):
    id: int
    tracking_code: str
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category: TicketCategoryRead
    requester_user_id: int | None
    requester_name: str
    requester_email: str
    requester_department: str
    assigned_to_id: int | None
    assigned_to_name: str | None = None
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None
    fulfilled_at: datetime | None
    comments: list[TicketCommentRead] = []


class TicketPublicTrackRead(BaseModel):
    tracking_code: str
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category_name: str
    requester_name: str
    requester_department: str
    created_at: datetime
    approved_at: datetime | None
    fulfilled_at: datetime | None
    comments: list[TicketCommentRead] = []
