from pydantic import BaseModel, Field

from app.schemas.common import LocalEmail


class LoginRequest(BaseModel):
    email: LocalEmail
    password: str = Field(min_length=1)


class UserSummary(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary
