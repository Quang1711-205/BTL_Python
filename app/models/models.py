from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Date,
    Enum, ForeignKey, JSON, Float
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base
import enum
from sqlalchemy import Enum as SAEnum
from datetime import datetime


# ─────────────────────────── ENUMS ───────────────────────────

class UserRole(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    team_leader = "team_leader"
    hr = "hr"
    staff = "staff"


class StatusType(str, enum.Enum):
    staff = "staff"
    trainee = "trainee"
    candidate = "candidate"


class MeetingType(str, enum.Enum):
    training = "training"
    briefing = "briefing"
    team = "team"
    general = "general"


class InvitationStatus(str, enum.Enum):
    invited = "invited"
    confirmed = "confirmed"
    absent = "absent"
    late = "late"
    excused = "excused"


class ReminderType(str, enum.Enum):
    staff = "staff"
    trainee = "trainee"
    candidate = "candidate"
    all = "all"


class ReminderTarget(str, enum.Enum):
    all = "all"
    by_team = "by_team"
    by_status = "by_status"
    by_ids = "by_ids"


class ContactType(str, enum.Enum):
    call = "call"
    sms = "sms"
    zalo = "zalo"
    meeting = "meeting"
    email = "email"


class TrainingItemType(str, enum.Enum):
    course = "course"
    test = "test"
    session = "session"


class CandidatePipelineStatus(str, enum.Enum):
    new = "new"                         # Mới nộp
    reviewing = "reviewing"             # Đang xem xét
    interview_scheduled = "interview_scheduled"  # Đã hẹn PV
    interviewed = "interviewed"         # Đã phỏng vấn
    accepted = "accepted"               # Đã nhận
    rejected = "rejected"               # Đã từ chối
    dropped = "dropped"                 # Bỏ ngang / Đã loại


class TraineeCareKPI(str, enum.Enum):
    """6 KPI bắt buộc để học viên đủ điều kiện chuyển CV"""
    session_offline    = "session_offline"    # Hoàn thành 2 buổi học trực tiếp
    elearning          = "elearning"          # Hoàn thành chuyên đề Elearning
    exam               = "exam"              # KQ thi đạt
    round3_president   = "round3_president"  # Vòng 3 Gặp Chủ tịch
    links_50           = "links_50"          # Hoàn thành 50 links (khảo sát nhà)
    app_activated      = "app_activated"     # Vào App (kích hoạt tài khoản)
 
class TraineeCareKPIStatus(str, enum.Enum):
    pending    = "pending"     # Chưa làm
    in_progress = "in_progress" # Đang làm
    completed  = "completed"   # Hoàn thành
    failed     = "failed"      # Không đạt (dùng cho KQ thi)
 
class CourseStatus(str, enum.Enum):
    upcoming   = "upcoming"    # Sắp khai giảng
    ongoing    = "ongoing"     # Đang diễn ra
    completed  = "completed"   # Đã kết thúc
    cancelled  = "cancelled"   # Hủy
 


# ─────────────────────────── MODELS ───────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    phone = Column(String(20))
    role = Column(Enum(UserRole), default=UserRole.staff)
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    led_teams = relationship("Team", back_populates="leader", foreign_keys="Team.leader_user_id")
    staffs = relationship("Staff", back_populates="user")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), unique=True)
    description = Column(Text)
    leader_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    region = Column(String(200))   # khu vực phụ trách
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    leader = relationship("User", back_populates="led_teams", foreign_keys=[leader_user_id])
    staffs = relationship("Staff", back_populates="team")
    trainees = relationship("Trainee", back_populates="team")
    candidates = relationship("Candidate", back_populates="team")
    meetings = relationship("Meeting", back_populates="team")


class Status(Base):
    __tablename__ = "statuses"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    type = Column(Enum(StatusType), nullable=False)
    color = Column(String(20), default="#6B7280")  # hex màu hiển thị UI
    is_active = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Staff(Base):
    __tablename__ = "staffs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    code = Column(String(50), unique=True, index=True)
    fullname = Column(String(255), nullable=False)
    phone = Column(String(20), index=True)
    email = Column(String(255), index=True)
    id_card = Column(String(20))            # CCCD/CMND
    date_of_birth = Column(Date)
    address = Column(Text)
    avatar_url = Column(String(500))
    date_joined = Column(Date)
    date_left = Column(Date, nullable=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=True)
    last_status_change = Column(DateTime(timezone=True))
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="staffs")
    team = relationship("Team", back_populates="staffs")
    status = relationship("Status", foreign_keys=[status_id])
    status_histories = relationship("StaffStatusHistory", back_populates="staff")
    contact_logs = relationship("ContactLog", back_populates="staff")
    meeting_invitations = relationship("MeetingInvitation", back_populates="staff")
    qas = relationship("StaffQA", back_populates="staff")
    care_sessions = relationship("StaffCareSession", back_populates="staff")


class StaffStatusHistory(Base):
    __tablename__ = "staff_status_histories"

    id = Column(Integer, primary_key=True, index=True)
    staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=False)
    old_status_id = Column(Integer, ForeignKey("statuses.id"), nullable=True)
    new_status_id = Column(Integer, ForeignKey("statuses.id"), nullable=False)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    note = Column(Text)
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    staff = relationship("Staff", back_populates="status_histories")
    old_status = relationship("Status", foreign_keys=[old_status_id])
    new_status = relationship("Status", foreign_keys=[new_status_id])
    changed_by = relationship("User", foreign_keys=[changed_by_user_id])


class Trainee(Base):
    __tablename__ = "trainees"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    code = Column(String(50), unique=True, index=True)
    fullname = Column(String(255), nullable=False)
    phone = Column(String(20), index=True)
    email = Column(String(255))
    date_of_birth = Column(Date)
    address = Column(Text)
    avatar_url = Column(String(500))
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=True)
    start_date = Column(Date)
    expected_end_date = Column(Date)
    training_program = Column(String(500))
    mentor_staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    converted_to_staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    converted_at = Column(DateTime(timezone=True))
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # ── Thông tin cá nhân bổ sung ──────────────────────────────────────────
    cccd            = Column(String(20),  nullable=True)   # CCCD/CMND
    facebook_url    = Column(String(500), nullable=True)   # Link FB cá nhân
    phone_relative  = Column(String(20),  nullable=True)   # SĐT người thân
    region          = Column(String(200), nullable=True)   # Khu vực hoạt động (Nam Từ Liêm, Hà Đông...)
 
    # ── Nguồn & giới thiệu ────────────────────────────────────────────────
    source          = Column(String(100), nullable=True)   # Nguồn tuyển (CV Linh, PP Hoàng...)
    referrer_staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)  # CV giới thiệu
 
    # ── Khóa học ──────────────────────────────────────────────────────────
    course_id       = Column(Integer, ForeignKey("courses.id"), nullable=True)
    course_retry_id = Column(Integer, ForeignKey("courses.id"), nullable=True)  # Thi lại khóa khác
 
    # ── Kết quả học tập ───────────────────────────────────────────────────
    exam_score      = Column(Float,   nullable=True)       # Điểm thi (0-100)
    exam_result     = Column(String(50), nullable=True)    # "Đạt" / "Không đạt" / "Vắng"
    exam_note       = Column(Text,    nullable=True)       # Ghi chú kết quả thi
 
    # ── App & hệ thống ────────────────────────────────────────────────────
    app_username    = Column(String(100), nullable=True)   # Tài khoản App nội bộ
    zalo_group_added = Column(Boolean, default=False)      # Đã thêm vào nhóm Zalo chưa
    photo_url       = Column(String(500), nullable=True)   # Ảnh thẻ/avatar
 
    # ── Flag tổng hợp ─────────────────────────────────────────────────────
    ready_to_convert = Column(Boolean, default=False)      # Đủ 6 KPI → True tự động
 
    # ── Relationships ─────────────────────────────────────────────────────
    referrer_staff = relationship("Staff",  foreign_keys=[referrer_staff_id])
    course         = relationship("Course", foreign_keys=[course_id],       back_populates="trainees")
    course_retry   = relationship("Course", foreign_keys=[course_retry_id])
    care_sessions  = relationship("TraineeCareSession", back_populates="trainee")

    # Relationships
    team = relationship("Team", back_populates="trainees")
    status = relationship("Status", foreign_keys=[status_id])
    training_items = relationship("TrainingItem", back_populates="trainee")
    contact_logs = relationship("ContactLog", back_populates="trainee")
    meeting_invitations = relationship("MeetingInvitation", back_populates="trainee")
    mentor = relationship("Staff", foreign_keys=[mentor_staff_id])



class TrainingItem(Base):
    __tablename__ = "training_items"

    id = Column(Integer, primary_key=True, index=True)
    trainee_id = Column(Integer, ForeignKey("trainees.id"), nullable=False)
    type = Column(Enum(TrainingItemType), default=TrainingItemType.course)
    name = Column(String(500), nullable=False)
    description = Column(Text)
    scheduled_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    result = Column(String(200))        # pass/fail/score
    score = Column(Float)
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    trainee = relationship("Trainee", back_populates="training_items")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    fullname = Column(String(255), nullable=False)
    phone = Column(String(20), index=True)
    email = Column(String(255))
    date_of_birth = Column(Date)
    position = Column(String(200), default="Chuyên viên môi giới")
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    cv_url = Column(String(500))
    source = Column(String(200))        # Facebook, website, giới thiệu...
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=True)
    pipeline_status = Column(Enum(CandidatePipelineStatus), default=CandidatePipelineStatus.new)
    interview_at = Column(DateTime(timezone=True))
    note = Column(Text)
    converted_to_trainee_id = Column(Integer, ForeignKey("trainees.id"), nullable=True)
    converted_to_staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    converted_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # ── Thông tin cá nhân bổ sung ──────────────────────────────────────────
    cccd              = Column(String(20),  nullable=True)
    facebook_url      = Column(String(500), nullable=True)
    phone_relative    = Column(String(20),  nullable=True)   # SĐT người thân (để liên lạc backup)
    region            = Column(String(200), nullable=True)   # Khu vực đăng ký hoạt động
 
    # ── Nguồn tuyển ───────────────────────────────────────────────────────
    # (source đã có) — mở rộng thêm:
    referrer_staff_id   = Column(Integer, ForeignKey("staffs.id"),     nullable=True)
    referrer_candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=True)  # self-ref
 
    # ── Khóa học muốn đăng ký ────────────────────────────────────────────
    interested_course_id = Column(Integer, ForeignKey("courses.id"), nullable=True)
 
    # ── Ghi chú phỏng vấn ────────────────────────────────────────────────
    interview_note    = Column(Text,    nullable=True)
    interviewer_id    = Column(Integer, ForeignKey("users.id"), nullable=True)
 
    # ── Relationships ─────────────────────────────────────────────────────
    referrer_staff      = relationship("Staff",     foreign_keys=[referrer_staff_id])
    referrer_candidate  = relationship("Candidate", foreign_keys=[referrer_candidate_id], remote_side="Candidate.id")
    interested_course   = relationship("Course",    foreign_keys=[interested_course_id])
    interviewer         = relationship("User",      foreign_keys=[interviewer_id])

    team = relationship("Team", back_populates="candidates")
    status = relationship("Status", foreign_keys=[status_id])
    status_histories = relationship("CandidateStatusHistory", back_populates="candidate")
    contact_logs = relationship("ContactLog", back_populates="candidate")
    meeting_invitations = relationship("MeetingInvitation", back_populates="candidate")


class CandidateStatusHistory(Base):
    __tablename__ = "candidate_status_histories"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    old_pipeline_status = Column(Enum(CandidatePipelineStatus), nullable=True)
    new_pipeline_status = Column(Enum(CandidatePipelineStatus), nullable=False)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    note = Column(Text)
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    candidate = relationship("Candidate", back_populates="status_histories")
    changed_by = relationship("User", foreign_keys=[changed_by_user_id])


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    meeting_type = Column(Enum(MeetingType), default=MeetingType.general)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    duration_minutes = Column(Integer, default=60)
    venue = Column(String(500))
    is_online = Column(Boolean, default=False)
    online_link = Column(String(500))
    organizer_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)  # null = all teams
    is_cancelled = Column(Boolean, default=False)
    cancel_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    organizer = relationship("User", foreign_keys=[organizer_user_id])
    team = relationship("Team", back_populates="meetings")
    invitations = relationship("MeetingInvitation", back_populates="meeting")


class MeetingInvitation(Base):
    __tablename__ = "meeting_invitations"

    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"), nullable=False)
    staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    trainee_id = Column(Integer, ForeignKey("trainees.id"), nullable=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=True)
    status = Column(Enum(InvitationStatus), default=InvitationStatus.invited)
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    meeting = relationship("Meeting", back_populates="invitations")
    staff = relationship("Staff", back_populates="meeting_invitations")
    trainee = relationship("Trainee", back_populates="meeting_invitations")
    candidate = relationship("Candidate", back_populates="meeting_invitations")


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text)
    type = Column(Enum(ReminderType), default=ReminderType.staff)
    target_type = Column(Enum(ReminderTarget), default=ReminderTarget.all)
    target_ids = Column(JSON)           # list of IDs if target_type = by_ids
    target_team_ids = Column(JSON)      # list of team IDs if by_team
    send_at = Column(DateTime(timezone=True))
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime(timezone=True))
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_user_id])


class ContactLog(Base):
    __tablename__ = "contact_logs"

    id = Column(Integer, primary_key=True, index=True)
    staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    trainee_id = Column(Integer, ForeignKey("trainees.id"), nullable=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=True)
    contact_type = Column(Enum(ContactType), default=ContactType.call)
    contact_date = Column(DateTime(timezone=True), server_default=func.now())
    content = Column(Text)
    note = Column(Text)
    result = Column(String(200))
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    staff = relationship("Staff", back_populates="contact_logs")
    trainee = relationship("Trainee", back_populates="contact_logs")
    candidate = relationship("Candidate", back_populates="contact_logs")
    created_by = relationship("User", foreign_keys=[created_by_user_id])


class QADirection(str, enum.Enum):
    staff_asks   = "staff_asks"    # Chuyên viên hỏi khách
    client_asks  = "client_asks"   # Khách hỏi chuyên viên
 
 
class StaffQA(Base):
    __tablename__ = "staff_qas"
 
    id          = Column(Integer, primary_key=True, index=True)
    staff_id    = Column(Integer, ForeignKey("staffs.id"), nullable=False, index=True)
 
    direction   = Column(Enum(QADirection), default=QADirection.client_asks)
    # Người hỏi / người trả lời
    asker_name  = Column(String(255))          # tên khách hoặc tên CV
    question    = Column(Text, nullable=False)
    answer      = Column(Text)                 # null = chưa trả lời
    answered_at = Column(DateTime(timezone=True))
 
    topic       = Column(String(200))          # chủ đề tuỳ chọn
    note        = Column(Text)
 
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    updated_at  = Column(DateTime(timezone=True), onupdate=func.now())
 
    # Relationship
    staff = relationship("Staff", back_populates="qas")


class StaffActivityLevel(str, enum.Enum):
    focused_100   = "focused_100"    # Đang hoạt động tập trung 100%
    not_focused   = "not_focused"    # Đang hoạt động ko tập trung / làm 2 việc
    inactive      = "inactive"       # Không hoạt động
 
 
class StaffCareSession(Base):
    """Mỗi lần chăm CV = 1 session"""
    __tablename__ = "staff_care_sessions"
 
    id               = Column(Integer, primary_key=True, index=True)
    staff_id         = Column(Integer, ForeignKey("staffs.id"), nullable=False, index=True)
    cared_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
 
    activity_level   = Column(Enum(StaffActivityLevel), nullable=False)
    summary_note     = Column(Text)           # Ghi chú tổng kết buổi chăm
    next_action      = Column(Text)           # Hành động tiếp theo
    care_date        = Column(DateTime(timezone=True), server_default=func.now())
 
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    updated_at       = Column(DateTime(timezone=True), onupdate=func.now())
 
    # Relationships
    staff      = relationship("Staff",  back_populates="care_sessions")
    cared_by   = relationship("User",   foreign_keys=[cared_by_user_id])
    checklist  = relationship("StaffCareChecklist", back_populates="session", cascade="all, delete-orphan")
 
 
class StaffCareChecklist(Base):
    """Từng câu hỏi trong checklist của 1 buổi chăm"""
    __tablename__ = "staff_care_checklists"
 
    id          = Column(Integer, primary_key=True, index=True)
    session_id  = Column(Integer, ForeignKey("staff_care_sessions.id"), nullable=False, index=True)
 
    question    = Column(Text, nullable=False)
    answer      = Column(Text)
    is_asked    = Column(Boolean, default=False)   # đã hỏi chưa
    topic       = Column(String(100))              # nhóm câu hỏi: đăng_tin, video, khách...
 
    # Relationships
    session = relationship("StaffCareSession", back_populates="checklist")

class CareQuestionTemplate(Base):
    __tablename__ = "care_question_templates"

    id             = Column(Integer, primary_key=True, index=True)
    activity_level = Column(Enum(StaffActivityLevel), nullable=False, index=True)
    topic          = Column(String(100), nullable=False)
    question       = Column(Text, nullable=False)
    sort_order     = Column(Integer, default=0)
    is_active      = Column(Boolean, default=True)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())
    updated_at     = Column(DateTime(timezone=True), onupdate=func.now())




class Course(Base):
    __tablename__ = "courses"
 
    id          = Column(Integer, primary_key=True, index=True)
    code        = Column(String(50), unique=True, nullable=False)   # K47-25
    name        = Column(String(200), nullable=False)               # Khóa 47 - 2025
    description = Column(Text, nullable=True)
 
    # Lịch trình
    start_date      = Column(Date, nullable=True)
    end_date        = Column(Date, nullable=True)
    exam_date       = Column(Date, nullable=True)      # Ngày thi chính thức
    exam_date_retry = Column(Date, nullable=True)      # Ngày thi lại (nếu có)
 
    # Meta
    max_trainees    = Column(Integer, nullable=True)   # Sĩ số tối đa
    pass_score      = Column(Float, default=70.0)      # Điểm đạt (mặc định 70/100)
    status          = Column(SAEnum(CourseStatus), default=CourseStatus.upcoming)
    team_id         = Column(Integer, ForeignKey("teams.id"), nullable=True)  # Biệt đội phụ trách
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
 
    # Relationships
    team     = relationship("Team",    foreign_keys=[team_id])
    creator  = relationship("User",    foreign_keys=[created_by_user_id])
    trainees = relationship(
        "Trainee",
        back_populates="course",
        foreign_keys="Trainee.course_id",
        lazy="dynamic"
    )


class TraineeCareSession(Base):
    """
    Mỗi lần admin/đội trưởng check-in với học viên → tạo 1 session.
    Session gắn với thời điểm, người chăm, và snapshot KPI tại thời điểm đó.
 
    BA note:
    - Không phải mỗi session đều tick đủ KPI
    - Session dùng để lưu lịch sử tương tác + ghi chú
    - KPI thực sự lưu ở TraineeKPIProgress (persistent, 1 record/trainee)
    """
    __tablename__ = "trainee_care_sessions"
 
    id              = Column(Integer, primary_key=True, index=True)
    trainee_id      = Column(Integer, ForeignKey("trainees.id"), nullable=False)
    cared_by_user_id = Column(Integer, ForeignKey("users.id"),  nullable=True)
 
    care_date       = Column(DateTime, default=datetime.utcnow)
    summary_note    = Column(Text,    nullable=True)   # Tổng kết buổi chăm
    next_action     = Column(Text,    nullable=True)   # Việc cần làm tiếp theo
    contact_channel = Column(String(50), nullable=True)  # zalo | gặp_mặt | gọi_điện | email
 
    created_at = Column(DateTime, default=datetime.utcnow)
 
    # Relationships
    trainee   = relationship("Trainee", back_populates="care_sessions")
    cared_by  = relationship("User",    foreign_keys=[cared_by_user_id])
    kpi_updates = relationship("TraineeCareKPIUpdate", back_populates="session", cascade="all, delete-orphan")
 
 
class TraineeCareKPIUpdate(Base):
    """
    Ghi lại những KPI nào được cập nhật trong 1 buổi chăm.
    Đây là log thay đổi — dùng để audit trail.
 
    BA note:
    - Khi tick 1 KPI trong buổi chăm → tạo 1 record ở đây
    - Record thực sự lưu trạng thái KPI → TraineeKPIProgress
    """
    __tablename__ = "trainee_care_kpi_updates"
 
    id          = Column(Integer, primary_key=True, index=True)
    session_id  = Column(Integer, ForeignKey("trainee_care_sessions.id"), nullable=False)
    kpi_key     = Column(SAEnum(TraineeCareKPI), nullable=False)
    old_status  = Column(SAEnum(TraineeCareKPIStatus), nullable=True)
    new_status  = Column(SAEnum(TraineeCareKPIStatus), nullable=False)
    note        = Column(Text,    nullable=True)   # VD: "Điểm thi: 86/100"
    updated_at  = Column(DateTime, default=datetime.utcnow)
 
    # Relationships
    session = relationship("TraineeCareSession", back_populates="kpi_updates")
 
 
class TraineeKPIProgress(Base):
    """
    ĐÂY LÀ BẢNG CHÍNH — lưu trạng thái KPI hiện tại của từng học viên.
    Mỗi Trainee có đúng 6 records (1 per KPI) — khởi tạo khi tạo Trainee.
 
    BA note:
    - Đây là "source of truth" cho việc check ready_to_convert
    - Khi tất cả 6 KPI = completed → Trainee.ready_to_convert = True (auto)
    - completed_at lưu thời điểm KPI được tick hoàn thành
    - value lưu thông tin chi tiết (VD: điểm thi, link app...)
    """
    __tablename__ = "trainee_kpi_progress"
 
    id          = Column(Integer, primary_key=True, index=True)
    trainee_id  = Column(Integer, ForeignKey("trainees.id"), nullable=False)
    kpi_key     = Column(SAEnum(TraineeCareKPI), nullable=False)
 
    status      = Column(SAEnum(TraineeCareKPIStatus), default=TraineeCareKPIStatus.pending)
    value       = Column(String(500), nullable=True)  # Giá trị cụ thể: "86/100", "link app", "2/2 buổi"
    note        = Column(Text,        nullable=True)
    completed_at = Column(DateTime,   nullable=True)  # Khi nào hoàn thành
 
    updated_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at  = Column(DateTime, default=datetime.utcnow)
 
    # Relationships
    trainee     = relationship("Trainee", foreign_keys=[trainee_id])
    updated_by  = relationship("User",    foreign_keys=[updated_by_user_id])
 
    # Unique constraint: 1 trainee chỉ có 1 record per KPI
    __table_args__ = (
        # UniqueConstraint("trainee_id", "kpi_key", name="uq_trainee_kpi"),
        # Uncomment sau khi import UniqueConstraint từ sqlalchemy
        {},
    )
 
 
# ═══════════════════════════════════════════════════════════════════════════════
# KPI metadata — labels & descriptions cho UI
# ═══════════════════════════════════════════════════════════════════════════════
 
KPI_METADATA = {
    TraineeCareKPI.session_offline: {
        "label":       "2 buổi học trực tiếp",
        "description": "Hoàn thành đủ 2 buổi học offline tại văn phòng/biệt đội",
        "icon":        "🏫",
        "value_hint":  "VD: 2/2 buổi",
        "required":    True,
    },
    TraineeCareKPI.elearning: {
        "label":       "Chuyên đề Elearning",
        "description": "Hoàn thành tất cả chuyên đề trên nền tảng Elearning nội bộ",
        "icon":        "💻",
        "value_hint":  "VD: Đã hoàn thành 5/5 chuyên đề",
        "required":    True,
    },
    TraineeCareKPI.exam: {
        "label":       "KQ thi",
        "description": "Thi đạt điểm tối thiểu (thường 70/100 hoặc 80/100)",
        "icon":        "📝",
        "value_hint":  "VD: 86/100",
        "required":    True,
    },
    TraineeCareKPI.round3_president: {
        "label":       "Vòng 3 — Gặp Chủ tịch",
        "description": "Phỏng vấn vòng cuối với Chủ tịch/Ban lãnh đạo",
        "icon":        "🤝",
        "value_hint":  "VD: 15/05/2026 10:00",
        "required":    True,
    },
    TraineeCareKPI.links_50: {
        "label":       "50 Links khảo sát nhà",
        "description": "Hoàn thành khảo sát và đăng tối thiểu 50 tin nhà BĐS",
        "icon":        "🔗",
        "value_hint":  "VD: 50/50 links",
        "required":    True,
    },
    TraineeCareKPI.app_activated: {
        "label":       "Vào App",
        "description": "Kích hoạt tài khoản trên App nội bộ của công ty",
        "icon":        "📱",
        "value_hint":  "VD: username trên App",
        "required":    True,
    },
}