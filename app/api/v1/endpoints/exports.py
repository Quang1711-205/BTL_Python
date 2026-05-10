from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import datetime
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Staff, Trainee, Candidate, Meeting, MeetingInvitation,
    Team, User, InvitationStatus
)
from app.services.export_service import (
    export_staffs, export_trainees, export_candidates,
    export_meeting_attendance, export_team_summary
)

router = APIRouter()

def _xlsx_response(buf, filename: str) -> StreamingResponse:
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/staffs")
def export_staffs_excel(
    team_id: Optional[int] = None,
    status_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Staff).options(joinedload(Staff.team), joinedload(Staff.status))
    if team_id:
        q = q.filter(Staff.team_id == team_id)
    if status_id:
        q = q.filter(Staff.status_id == status_id)
    if is_active is True:
        q = q.filter(Staff.date_left.is_(None))
    elif is_active is False:
        q = q.filter(Staff.date_left.isnot(None))

    staffs = q.order_by(Staff.fullname).all()
    data = [
        {
            "code": s.code, "fullname": s.fullname,
            "phone": s.phone, "email": s.email,
            "id_card": s.id_card, "date_of_birth": s.date_of_birth,
            "team_name": s.team.name if s.team else "",
            "status_name": s.status.name if s.status else "",
            "date_joined": s.date_joined, "date_left": s.date_left,
            "note": s.note,
        }
        for s in staffs
    ]
    buf = export_staffs(data)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx_response(buf, f"chuyen_vien_{ts}.xlsx")


@router.get("/trainees")
def export_trainees_excel(
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Trainee).options(joinedload(Trainee.team), joinedload(Trainee.status))
    if team_id:
        q = q.filter(Trainee.team_id == team_id)

    trainees = q.order_by(Trainee.fullname).all()
    data = [
        {
            "code": t.code, "fullname": t.fullname,
            "phone": t.phone, "email": t.email,
            "team_name": t.team.name if t.team else "",
            "training_program": t.training_program,
            "status_name": t.status.name if t.status else "",
            "start_date": t.start_date, "expected_end_date": t.expected_end_date,
            "converted_to_staff_id": t.converted_to_staff_id,
            "note": t.note,
        }
        for t in trainees
    ]
    buf = export_trainees(data)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx_response(buf, f"hoc_vien_{ts}.xlsx")


@router.get("/candidates")
def export_candidates_excel(
    team_id: Optional[int] = None,
    pipeline_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Candidate).options(joinedload(Candidate.team))
    if team_id:
        q = q.filter(Candidate.team_id == team_id)
    if pipeline_status:
        q = q.filter(Candidate.pipeline_status == pipeline_status)

    candidates = q.order_by(Candidate.created_at.desc()).all()
    data = [
        {
            "fullname": c.fullname, "phone": c.phone, "email": c.email,
            "position": c.position, "source": c.source,
            "team_name": c.team.name if c.team else "",
            "pipeline_status": c.pipeline_status.value if c.pipeline_status else "",
            "interview_at": c.interview_at,
            "converted_to_trainee_id": c.converted_to_trainee_id,
            "converted_to_staff_id": c.converted_to_staff_id,
            "note": c.note,
        }
        for c in candidates
    ]
    buf = export_candidates(data)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx_response(buf, f"ung_vien_{ts}.xlsx")


@router.get("/meeting-attendance")
def export_meeting_attendance_excel(
    team_id: Optional[int] = None,
    meeting_type: Optional[str] = None,
    year: Optional[int] = None,
    month: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    from sqlalchemy import func as sqlfunc

    q = db.query(Meeting)
    if team_id:
        q = q.filter((Meeting.team_id == team_id) | (Meeting.team_id.is_(None)))
    if meeting_type:
        q = q.filter(Meeting.meeting_type == meeting_type)
    if year:
        q = q.filter(sqlfunc.year(Meeting.scheduled_at) == year)
    if month:
        q = q.filter(sqlfunc.month(Meeting.scheduled_at) == month)

    meetings = q.order_by(Meeting.scheduled_at.desc()).all()
    stats = []
    for m in meetings:
        invs = db.query(MeetingInvitation).filter(MeetingInvitation.meeting_id == m.id).all()
        total = len(invs)
        confirmed = sum(1 for i in invs if i.status == InvitationStatus.confirmed)
        absent    = sum(1 for i in invs if i.status == InvitationStatus.absent)
        excused   = sum(1 for i in invs if i.status == InvitationStatus.excused)
        late      = sum(1 for i in invs if i.status == InvitationStatus.late)
        rate      = round((confirmed + late) / total * 100, 1) if total else 0

        stats.append({
            "meeting_title": m.title, "meeting_type": m.meeting_type.value,
            "scheduled_at": m.scheduled_at,
            "total_invited": total, "confirmed": confirmed,
            "absent": absent, "excused": excused, "late": late,
            "attendance_rate": rate,
        })

    label = f"Thống kê họp"
    if year and month:
        label += f" T{month}/{year}"
    elif year:
        label += f" năm {year}"

    buf = export_meeting_attendance(stats, title=label)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx_response(buf, f"thong_ke_hop_{ts}.xlsx")


@router.get("/teams")
def export_teams_excel(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    from app.models.models import Team as TeamModel
    teams = db.query(TeamModel).options(joinedload(TeamModel.leader)).filter(TeamModel.is_active == True).all()

    data = []
    for t in teams:
        staff_cnt = db.query(Staff).filter(Staff.team_id == t.id).count()
        trainee_cnt = db.query(Trainee).filter(Trainee.team_id == t.id).count()
        candidate_cnt = db.query(Candidate).filter(Candidate.team_id == t.id).count()
        data.append({
            "code": t.code, "name": t.name,
            "leader_name": t.leader.full_name if t.leader else "",
            "region": t.region, "description": t.description,
            "staff_count": staff_cnt, "trainee_count": trainee_cnt, "candidate_count": candidate_cnt,
        })

    buf = export_team_summary(data)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return _xlsx_response(buf, f"biet_doi_{ts}.xlsx")
