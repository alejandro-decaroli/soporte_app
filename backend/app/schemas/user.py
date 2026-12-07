from datetime import datetime

from pydantic import BaseModel, Field

from app.models.user import UserRole
from app.schemas.common import LocalEmail


class UserCreate(BaseModel):
    email: LocalEmail
    full_name: str = Field(min_length=2, max_length=150)
    department: str = Field(min_length=1, max_length=120, default="General")
    role: UserRole = UserRole.EMPLOYEE
    password: str = Field(min_length=6, max_length=128)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    department: str | None = Field(default=None, min_length=1, max_length=120)
    role: UserRole | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)


class UserRead(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
