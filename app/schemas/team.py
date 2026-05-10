from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TeamBase(BaseModel):
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    leader_user_id: Optional[int] = None
    region: Optional[str] = None
    is_active: bool = True


class TeamCreate(TeamBase):
    pass


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    leader_user_id: Optional[int] = None
    region: Optional[str] = None
    is_active: Optional[bool] = None


class TeamLeaderInfo(BaseModel):
    id: int
    full_name: Optional[str] = None
    username: str

    class Config:
        from_attributes = True


class TeamResponse(TeamBase):
    id: int
    leader: Optional[TeamLeaderInfo] = None
    created_at: Optional[datetime] = None
    staff_count: Optional[int] = 0
    trainee_count: Optional[int] = 0
    candidate_count: Optional[int] = 0

    class Config:
        from_attributes = True


class TeamSummary(BaseModel):
    id: int
    name: str
    code: Optional[str] = None

    class Config:
        from_attributes = True
