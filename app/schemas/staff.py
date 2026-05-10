from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime


class StatusInfo(BaseModel):
    id: int
    code: str
    name: str
    color: Optional[str] = None

    class Config:
        from_attributes = True


class TeamInfo(BaseModel):
    id: int
    name: str
    code: Optional[str] = None

    class Config:
        from_attributes = True


class StaffBase(BaseModel):
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    id_card: Optional[str] = None
    date_of_birth: Optional[date] = None
    address: Optional[str] = None
    avatar_url: Optional[str] = None
    date_joined: Optional[date] = None
    date_left: Optional[date] = None
    team_id: Optional[int] = None
    status_id: Optional[int] = None
    note: Optional[str] = None


class StaffCreate(StaffBase):
    code: Optional[str] = None
    user_id: Optional[int] = None


class StaffUpdate(BaseModel):
    fullname: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    id_card: Optional[str] = None
    date_of_birth: Optional[date] = None
    address: Optional[str] = None
    avatar_url: Optional[str] = None
    date_joined: Optional[date] = None
    date_left: Optional[date] = None
    team_id: Optional[int] = None
    note: Optional[str] = None


class StaffStatusUpdate(BaseModel):
    status_id: int
    note: Optional[str] = None


class StaffStatusHistoryResponse(BaseModel):
    id: int
    old_status: Optional[StatusInfo] = None
    new_status: StatusInfo
    changed_at: datetime
    note: Optional[str] = None
    changed_by: Optional[dict] = None

    class Config:
        from_attributes = True


class StaffResponse(StaffBase):
    id: int
    code: Optional[str] = None
    user_id: Optional[int] = None
    status: Optional[StatusInfo] = None
    team: Optional[TeamInfo] = None
    last_status_change: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StaffListResponse(BaseModel):
    id: int
    code: Optional[str] = None
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    team: Optional[TeamInfo] = None
    status: Optional[StatusInfo] = None
    date_joined: Optional[date] = None
    date_left: Optional[date] = None

    class Config:
        from_attributes = True
