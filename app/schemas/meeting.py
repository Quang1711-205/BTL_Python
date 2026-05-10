from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.models import (
    MeetingType, InvitationStatus, ReminderType,
    ReminderTarget, ContactType
)


# ─── Meeting ───

class MeetingBase(BaseModel):
    title: str
    description: Optional[str] = None
    meeting_type: MeetingType = MeetingType.general
    scheduled_at: datetime
    duration_minutes: int = 60
    venue: Optional[str] = None
    is_online: bool = False
    online_link: Optional[str] = None
    team_id: Optional[int] = None


class MeetingCreate(MeetingBase):
    pass


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    meeting_type: Optional[MeetingType] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    venue: Optional[str] = None
    is_online: Optional[bool] = None
    online_link: Optional[str] = None
    team_id: Optional[int] = None
    is_cancelled: Optional[bool] = None
    cancel_reason: Optional[str] = None


class InviteBulkRequest(BaseModel):
    staff_ids: Optional[List[int]] = []
    trainee_ids: Optional[List[int]] = []
    candidate_ids: Optional[List[int]] = []


class InviteByTeamRequest(BaseModel):
    team_id: int
    include_trainees: bool = True
    include_candidates: bool = False


class AttendanceUpdateRequest(BaseModel):
    invitations: List[dict]   # [{id: int, status: InvitationStatus, note: str?}]


class InvitationResponse(BaseModel):
    id: int
    meeting_id: int
    staff_id: Optional[int] = None
    trainee_id: Optional[int] = None
    candidate_id: Optional[int] = None
    status: InvitationStatus
    note: Optional[str] = None
    person_name: Optional[str] = None
    person_type: Optional[str] = None
    team_name: Optional[str] = None

    class Config:
        from_attributes = True


class MeetingResponse(MeetingBase):
    id: int
    organizer_user_id: Optional[int] = None
    is_cancelled: bool
    cancel_reason: Optional[str] = None
    invitation_count: Optional[int] = 0
    confirmed_count: Optional[int] = 0
    absent_count: Optional[int] = 0
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class MeetingStatsResponse(BaseModel):
    meeting_id: int
    meeting_title: str
    scheduled_at: datetime
    total_invited: int
    confirmed: int
    absent: int
    excused: int
    late: int
    not_responded: int
    attendance_rate: float


# ─── Reminder ───

class ReminderBase(BaseModel):
    title: str
    content: Optional[str] = None
    type: ReminderType = ReminderType.staff
    target_type: ReminderTarget = ReminderTarget.all
    target_ids: Optional[List[int]] = None
    target_team_ids: Optional[List[int]] = None
    send_at: Optional[datetime] = None


class ReminderCreate(ReminderBase):
    pass


class ReminderUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    type: Optional[ReminderType] = None
    target_type: Optional[ReminderTarget] = None
    target_ids: Optional[List[int]] = None
    target_team_ids: Optional[List[int]] = None
    send_at: Optional[datetime] = None


class ReminderResponse(ReminderBase):
    id: int
    is_sent: bool
    sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─── ContactLog ───

class ContactLogBase(BaseModel):
    staff_id: Optional[int] = None
    trainee_id: Optional[int] = None
    candidate_id: Optional[int] = None
    contact_type: ContactType = ContactType.call
    contact_date: Optional[datetime] = None
    content: Optional[str] = None
    note: Optional[str] = None
    result: Optional[str] = None


class ContactLogCreate(ContactLogBase):
    pass


class ContactLogResponse(ContactLogBase):
    id: int
    created_by_user_id: Optional[int] = None
    created_at: Optional[datetime] = None
    person_name: Optional[str] = None

    class Config:
        from_attributes = True


# ─── Status ───

class StatusBase(BaseModel):
    code: str
    name: str
    type: str
    color: Optional[str] = "#6B7280"
    is_active: bool = True
    sort_order: int = 0


class StatusCreate(StatusBase):
    pass


class StatusUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class StatusResponse(StatusBase):
    id: int

    class Config:
        from_attributes = True


# ─── Common pagination ───

class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    pages: int
    items: list
