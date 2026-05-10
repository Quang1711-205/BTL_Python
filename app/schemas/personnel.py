from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from app.models.models import TrainingItemType, CandidatePipelineStatus


# ─── Trainee ───

class TraineeBase(BaseModel):
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    date_of_birth: Optional[date] = None
    address: Optional[str] = None
    avatar_url: Optional[str] = None
    team_id: Optional[int] = None
    status_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_end_date: Optional[date] = None
    training_program: Optional[str] = None
    mentor_staff_id: Optional[int] = None
    note: Optional[str] = None


class TraineeCreate(TraineeBase):
    code: Optional[str] = None
    user_id: Optional[int] = None


class TraineeUpdate(BaseModel):
    fullname: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    date_of_birth: Optional[date] = None
    address: Optional[str] = None
    avatar_url: Optional[str] = None
    team_id: Optional[int] = None
    status_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_end_date: Optional[date] = None
    training_program: Optional[str] = None
    mentor_staff_id: Optional[int] = None
    note: Optional[str] = None


class TraineeConvertToStaff(BaseModel):
    date_joined: Optional[date] = None
    team_id: Optional[int] = None
    status_id: Optional[int] = None
    note: Optional[str] = None


class TrainingItemCreate(BaseModel):
    type: TrainingItemType = TrainingItemType.course
    name: str
    description: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    note: Optional[str] = None


class TrainingItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[str] = None
    score: Optional[float] = None
    note: Optional[str] = None


class TrainingItemResponse(BaseModel):
    id: int
    type: TrainingItemType
    name: str
    description: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[str] = None
    score: Optional[float] = None
    note: Optional[str] = None

    class Config:
        from_attributes = True


class TraineeResponse(TraineeBase):
    id: int
    code: Optional[str] = None
    user_id: Optional[int] = None
    status: Optional[dict] = None
    team: Optional[dict] = None
    converted_to_staff_id: Optional[int] = None
    converted_at: Optional[datetime] = None
    training_items: Optional[List[TrainingItemResponse]] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TraineeListResponse(BaseModel):
    id: int
    code: Optional[str] = None
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    team: Optional[dict] = None
    status: Optional[dict] = None
    start_date: Optional[date] = None
    expected_end_date: Optional[date] = None
    training_program: Optional[str] = None

    class Config:
        from_attributes = True


# ─── Candidate ───

class CandidateBase(BaseModel):
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    date_of_birth: Optional[date] = None
    position: Optional[str] = "Chuyên viên môi giới"
    team_id: Optional[int] = None
    cv_url: Optional[str] = None
    source: Optional[str] = None
    pipeline_status: CandidatePipelineStatus = CandidatePipelineStatus.new
    interview_at: Optional[datetime] = None
    note: Optional[str] = None


class CandidateCreate(CandidateBase):
    pass


class CandidateUpdate(BaseModel):
    fullname: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    date_of_birth: Optional[date] = None
    position: Optional[str] = None
    team_id: Optional[int] = None
    cv_url: Optional[str] = None
    source: Optional[str] = None
    interview_at: Optional[datetime] = None
    note: Optional[str] = None


class CandidatePipelineUpdate(BaseModel):
    pipeline_status: CandidatePipelineStatus
    note: Optional[str] = None


class CandidateConvert(BaseModel):
    convert_to: str  # "trainee" or "staff"
    team_id: Optional[int] = None
    status_id: Optional[int] = None
    date_joined: Optional[date] = None
    note: Optional[str] = None


class CandidateStatusHistoryResponse(BaseModel):
    id: int
    old_pipeline_status: Optional[CandidatePipelineStatus] = None
    new_pipeline_status: CandidatePipelineStatus
    changed_at: datetime
    note: Optional[str] = None

    class Config:
        from_attributes = True


class CandidateResponse(CandidateBase):
    id: int
    status: Optional[dict] = None
    team: Optional[dict] = None
    converted_to_trainee_id: Optional[int] = None
    converted_to_staff_id: Optional[int] = None
    converted_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CandidateListResponse(BaseModel):
    id: int
    fullname: str
    phone: Optional[str] = None
    email: Optional[str] = None
    position: Optional[str] = None
    source: Optional[str] = None
    team: Optional[dict] = None
    pipeline_status: CandidatePipelineStatus
    interview_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
