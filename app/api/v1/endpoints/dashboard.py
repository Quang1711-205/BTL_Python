from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime, date, timedelta
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Staff, Trainee, Candidate, Meeting, MeetingInvitation,
    Team, User, InvitationStatus, CandidatePipelineStatus, StaffCareSession, StaffCareChecklist 
)
from sqlalchemy.orm import joinedload
router = APIRouter()

@router.get("/care-stats")
def care_stats(
    filter_type: str          = Query(default="month"),
    year:        int           = Query(default=datetime.utcnow().year),
    month:       Optional[int] = None,
    week:        Optional[int] = None,
    db:          Session       = Depends(get_db),
    current_user: User         = Depends(get_current_active_user),
):
    q = db.query(StaffCareSession)

    if filter_type == "week" and week:
        start = datetime.strptime(f"{year}-W{week:02d}-1", "%Y-W%W-%w")
        end   = start + timedelta(days=7)
        q = q.filter(StaffCareSession.care_date >= start, StaffCareSession.care_date < end)
    elif filter_type == "month" and month:
        q = q.filter(
            func.year(StaffCareSession.care_date)  == year,
            func.month(StaffCareSession.care_date) == month,
        )
    else:
        q = q.filter(func.year(StaffCareSession.care_date) == year)

    # ← Thêm joinedload staff + team
    sessions = q.options(
        joinedload(StaffCareSession.checklist),
        joinedload(StaffCareSession.staff).joinedload(Staff.team),
    ).all()

    total_sessions  = len(sessions)
    total_questions = sum(len(s.checklist) for s in sessions)
    total_asked     = sum(c.is_asked for s in sessions for c in s.checklist)
    ask_rate        = round(total_asked / total_questions * 100, 1) if total_questions else 0

    level_counts = {"focused_100": 0, "not_focused": 0, "inactive": 0}
    for s in sessions:
        lv = s.activity_level.value if hasattr(s.activity_level, 'value') else s.activity_level
        if lv in level_counts:
            level_counts[lv] += 1

    # ← Thêm staff_details
    staff_map = {}
    for s in sessions:
        sid = s.staff_id
        if sid not in staff_map:
            staff_map[sid] = {
                "fullname":   s.staff.fullname if s.staff else "—",
                "team":       s.staff.team.name if s.staff and s.staff.team else "—",
                "sessions":   0,
                "asked":      0,
                "total_q":    0,
                "last_level": None,
            }
        d = staff_map[sid]
        d["sessions"]   += 1
        d["asked"]      += sum(1 for c in s.checklist if c.is_asked)
        d["total_q"]    += len(s.checklist)
        d["last_level"]  = s.activity_level.value if hasattr(s.activity_level, 'value') else s.activity_level

    staff_details = sorted(staff_map.values(), key=lambda x: x["sessions"], reverse=True)

    return {
        "total_sessions":  total_sessions,
        "total_questions": total_questions,
        "total_asked":     total_asked,
        "ask_rate":        ask_rate,
        "level_counts":    level_counts,
        "staff_details":   staff_details,  # ← thêm
    }

@router.get("/overview")
def dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Top-level KPIs for dashboard"""
    total_staff = db.query(Staff).count()
    active_staff = db.query(Staff).filter(Staff.date_left.is_(None)).count()
    resigned_staff = db.query(Staff).filter(Staff.date_left.isnot(None)).count()

    total_trainees = db.query(Trainee).count()
    active_trainees = db.query(Trainee).filter(Trainee.converted_to_staff_id.is_(None)).count()

    total_candidates = db.query(Candidate).count()
    pipeline_counts = {s.value: 0 for s in CandidatePipelineStatus}
    for row in db.query(Candidate.pipeline_status, func.count()).group_by(Candidate.pipeline_status).all():
        pipeline_counts[row[0].value] = row[1]

    total_teams = db.query(Team).filter(Team.is_active == True).count()

    # New this month
    now = datetime.utcnow()
    first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    new_staff_this_month = db.query(Staff).filter(Staff.date_joined >= first_of_month.date()).count()
    new_candidates_this_month = db.query(Candidate).filter(Candidate.created_at >= first_of_month).count()

    return {
        "staff": {
            "total": total_staff,
            "active": active_staff,
            "resigned": resigned_staff,
            "new_this_month": new_staff_this_month,
        },
        "trainees": {
            "total": total_trainees,
            "active": active_trainees,
            "converted": total_trainees - active_trainees,
        },
        "candidates": {
            "total": total_candidates,
            "by_pipeline": pipeline_counts,
            "new_this_month": new_candidates_this_month,
        },
        "teams": {"total": total_teams},
    }


@router.get("/meeting-stats")
def meeting_statistics(
    team_id: Optional[int] = None,
    meeting_type: Optional[str] = None,
    year: Optional[int] = None,
    month: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Statistics for meetings: attendance rates, per meeting summary"""
    q = db.query(Meeting)

    if team_id:
        q = q.filter((Meeting.team_id == team_id) | (Meeting.team_id.is_(None)))
    if meeting_type:
        q = q.filter(Meeting.meeting_type == meeting_type)
    if year:
        q = q.filter(func.year(Meeting.scheduled_at) == year)
    if month:
        q = q.filter(func.month(Meeting.scheduled_at) == month)

    meetings = q.order_by(Meeting.scheduled_at.desc()).all()

    stats = []
    for m in meetings:
        invitations = db.query(MeetingInvitation).filter(MeetingInvitation.meeting_id == m.id).all()
        total = len(invitations)
        confirmed = sum(1 for i in invitations if i.status == InvitationStatus.confirmed)
        absent = sum(1 for i in invitations if i.status == InvitationStatus.absent)
        excused = sum(1 for i in invitations if i.status == InvitationStatus.excused)
        late = sum(1 for i in invitations if i.status == InvitationStatus.late)
        not_responded = sum(1 for i in invitations if i.status == InvitationStatus.invited)

        attendance_rate = round((confirmed + late) / total * 100, 1) if total > 0 else 0

        stats.append({
            "meeting_id": m.id,
            "meeting_title": m.title,
            "meeting_type": m.meeting_type,
            "scheduled_at": m.scheduled_at,
            "is_cancelled": m.is_cancelled,
            "total_invited": total,
            "confirmed": confirmed,
            "absent": absent,
            "excused": excused,
            "late": late,
            "not_responded": not_responded,
            "attendance_rate": attendance_rate,
        })

    # Summary totals
    total_meetings = len(stats)
    avg_attendance = round(sum(s["attendance_rate"] for s in stats) / total_meetings, 1) if total_meetings else 0

    return {
        "summary": {
            "total_meetings": total_meetings,
            "avg_attendance_rate": avg_attendance,
        },
        "meetings": stats,
    }


@router.get("/staff-attendance")
def staff_attendance_report(
    team_id: Optional[int] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Per-person attendance rates across meetings"""
    q = db.query(Staff)
    if team_id:
        q = q.filter(Staff.team_id == team_id)
    staffs = q.all()

    report = []
    for s in staffs:
        invs = db.query(MeetingInvitation).filter(MeetingInvitation.staff_id == s.id)
        if from_date or to_date:
            invs = invs.join(Meeting, MeetingInvitation.meeting_id == Meeting.id)
            if from_date:
                invs = invs.filter(Meeting.scheduled_at >= datetime.combine(from_date, datetime.min.time()))
            if to_date:
                invs = invs.filter(Meeting.scheduled_at <= datetime.combine(to_date, datetime.max.time()))

        all_invs = invs.all()
        total = len(all_invs)
        attended = sum(1 for i in all_invs if i.status in (InvitationStatus.confirmed, InvitationStatus.late))
        absent = sum(1 for i in all_invs if i.status == InvitationStatus.absent)

        attendance_rate = round(attended / total * 100, 1) if total > 0 else None

        report.append({
            "staff_id": s.id,
            "code": s.code,
            "fullname": s.fullname,
            "team": {"id": s.team.id, "name": s.team.name} if s.team else None,
            "total_invited": total,
            "attended": attended,
            "absent": absent,
            "attendance_rate": attendance_rate,
            "flag_low_attendance": attendance_rate is not None and attendance_rate < 50,
        })

    # Sort by attendance_rate ascending (worst first)
    report.sort(key=lambda x: (x["attendance_rate"] is None, x["attendance_rate"] or 0))
    return {"staff_count": len(report), "report": report}


@router.get("/monthly-summary")
def monthly_summary(
    year: int = Query(default=datetime.utcnow().year),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Monthly breakdown: new staff, new candidates, meetings held"""
    result = []
    for month in range(1, 13):
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)

        new_staff = db.query(Staff).filter(
            Staff.date_joined >= start.date(), Staff.date_joined < end.date()
        ).count()
        new_trainees = db.query(Trainee).filter(
            Trainee.created_at >= start, Trainee.created_at < end
        ).count()
        new_candidates = db.query(Candidate).filter(
            Candidate.created_at >= start, Candidate.created_at < end
        ).count()
        meetings_held = db.query(Meeting).filter(
            Meeting.scheduled_at >= start, Meeting.scheduled_at < end,
            Meeting.is_cancelled == False
        ).count()

        result.append({
            "month": month,
            "label": f"T{month}/{year}",
            "new_staff": new_staff,
            "new_trainees": new_trainees,
            "new_candidates": new_candidates,
            "meetings_held": meetings_held,
        })

    return {"year": year, "months": result}
