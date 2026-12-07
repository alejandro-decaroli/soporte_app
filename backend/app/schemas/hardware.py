from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.hardware import HardwareStatus


class HardwareItemCreate(BaseModel):
    asset_tag: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=150)
    category: str = Field(min_length=2, max_length=80)
    serial_number: str | None = Field(default=None, max_length=120)
    notes: str = Field(default="", max_length=1000)


class HardwareItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    serial_number: str | None = Field(default=None, max_length=120)
    status: HardwareStatus | None = None
    notes: str | None = Field(default=None, max_length=1000)


class HardwareItemRead(BaseModel):
    id: int
    asset_tag: str
    name: str
    category: str
    serial_number: str | None
    status: HardwareStatus
    notes: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HardwareLoanCreate(BaseModel):
    hardware_item_id: int
    ticket_id: int | None = None
    borrower_user_id: int | None = None
    borrower_name: str | None = Field(default=None, min_length=2, max_length=150)
    borrower_department: str | None = Field(default=None, min_length=1, max_length=120)
    expected_return_at: date | None = None


class HardwareLoanReturn(BaseModel):
    return_notes: str = Field(default="", max_length=1000)
    next_item_status: HardwareStatus = HardwareStatus.DISPONIBLE


class HardwareLoanRead(BaseModel):
    id: int
    hardware_item_id: int
    hardware_asset_tag: str
    hardware_name: str
    hardware_category: str
    ticket_id: int | None
    ticket_tracking_code: str | None = None
    borrower_user_id: int | None
    borrower_name: str
    borrower_department: str
    issued_by_id: int
    issued_by_name: str
    loaned_at: datetime
    expected_return_at: date | None
    returned_at: datetime | None
    returned_by_id: int | None
    returned_by_name: str | None = None
    return_notes: str
    is_returned: bool
