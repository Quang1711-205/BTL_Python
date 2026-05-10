from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from datetime import datetime
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Meeting, MeetingInvitation, Staff, Trainee, Candidate, User,
    InvitationStatus
)
from app.schemas.meeting import (
    MeetingCreate, MeetingUpdate,
    InviteBulkRequest, InviteByTeamRequest, AttendanceUpdateRequest
)

router = APIRouter()


@router.get("", response_model=dict)
def list_meetings(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    team_id: Optional[int] = None,
    meeting_type: Optional[str] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Meeting)

    if search:
        q = q.filter(Meeting.title.ilike(f"%{search}%"))
    if team_id:
        q = q.filter((Meeting.team_id == team_id) | (Meeting.team_id.is_(None)))
    if meeting_type:
        q = q.filter(Meeting.meeting_type == meeting_type)
    if from_date:
        q = q.filter(Meeting.scheduled_at >= from_date)
    if to_date:
        q = q.filter(Meeting.scheduled_at <= to_date)

    total = q.count()
    items = q.order_by(Meeting.scheduled_at.desc()).offset((page - 1) * size).limit(size).all()

    result = []
    for m in items:
        inv_count = db.query(MeetingInvitation).filter(MeetingInvitation.meeting_id == m.id).count()
        confirmed = db.query(MeetingInvitation).filter(
            MeetingInvitation.meeting_id == m.id,
            MeetingInvitation.status == InvitationStatus.confirmed
        ).count()
        result.append({
            "id": m.id, "title": m.title, "meeting_type": m.meeting_type,
            "scheduled_at": m.scheduled_at, "duration_minutes": m.duration_minutes,
            "is_online": m.is_online, "venue": m.venue,
            "is_cancelled": m.is_cancelled,
            "team_id": m.team_id,
            "invitation_count": inv_count,
            "confirmed_count": confirmed,
        })

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": result,
    }


@router.post("", response_model=dict, status_code=201)
def create_meeting(
    payload: MeetingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    meeting = Meeting(**payload.model_dump(), organizer_user_id=current_user.id)
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return {"id": meeting.id, "title": meeting.title, "message": "Tạo buổi họp thành công"}


@router.get("/{meeting_id}", response_model=dict)
def get_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi họp")

    invitations = db.query(MeetingInvitation).filter(
        MeetingInvitation.meeting_id == meeting_id
    ).all()

    def resolve_name(inv):
        if inv.staff_id:
            s = db.query(Staff).filter(Staff.id == inv.staff_id).first()
            return s.fullname if s else "?", "staff", getattr(s.team, "name", None) if s and s.team else None
        elif inv.trainee_id:
            t = db.query(Trainee).filter(Trainee.id == inv.trainee_id).first()
            return t.fullname if t else "?", "trainee", getattr(t.team, "name", None) if t and t.team else None
        elif inv.candidate_id:
            c = db.query(Candidate).filter(Candidate.id == inv.candidate_id).first()
            return c.fullname if c else "?", "candidate", None
        return "?", "unknown", None

    inv_list = []
    for inv in invitations:
        name, ptype, team_name = resolve_name(inv)
        inv_list.append({
            "id": inv.id,
            "staff_id": inv.staff_id, "trainee_id": inv.trainee_id, "candidate_id": inv.candidate_id,
            "person_name": name, "person_type": ptype, "team_name": team_name,
            "status": inv.status, "note": inv.note,
        })

    stats = {s.value: 0 for s in InvitationStatus}
    for inv in invitations:
        stats[inv.status.value] += 1

    return {
        "id": meeting.id, "title": meeting.title,
        "description": meeting.description, "meeting_type": meeting.meeting_type,
        "scheduled_at": meeting.scheduled_at, "duration_minutes": meeting.duration_minutes,
        "venue": meeting.venue, "is_online": meeting.is_online,
        "online_link": meeting.online_link,
        "is_cancelled": meeting.is_cancelled, "cancel_reason": meeting.cancel_reason,
        "team_id": meeting.team_id, "organizer_user_id": meeting.organizer_user_id,
        "created_at": meeting.created_at,
        "invitations": inv_list,
        "stats": stats,
    }


@router.put("/{meeting_id}", response_model=dict)
def update_meeting(
    meeting_id: int,
    payload: MeetingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi họp")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(meeting, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.delete("/{meeting_id}")
def delete_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi họp")

    db.delete(meeting)
    db.commit()
    return {"message": "Đã xoá buổi họp"}


# ─── Invitations ───

@router.post("/{meeting_id}/invite", response_model=dict)
def invite_bulk(
    meeting_id: int,
    payload: InviteBulkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi họp")

    added = 0
    skipped = 0

    def add_invitation(staff_id=None, trainee_id=None, candidate_id=None):
        nonlocal added, skipped
        existing = db.query(MeetingInvitation).filter(
            MeetingInvitation.meeting_id == meeting_id,
            MeetingInvitation.staff_id == staff_id,
            MeetingInvitation.trainee_id == trainee_id,
            MeetingInvitation.candidate_id == candidate_id,
        ).first()
        if existing:
            skipped += 1
            return
        inv = MeetingInvitation(
            meeting_id=meeting_id,
            staff_id=staff_id, trainee_id=trainee_id, candidate_id=candidate_id
        )
        db.add(inv)
        added += 1

    for sid in (payload.staff_ids or []):
        add_invitation(staff_id=sid)
    for tid in (payload.trainee_ids or []):
        add_invitation(trainee_id=tid)
    for cid in (payload.candidate_ids or []):
        add_invitation(candidate_id=cid)

    db.commit()
    return {"message": f"Đã mời {added} người, bỏ qua {skipped} người đã mời trước đó"}


@router.post("/{meeting_id}/invite-by-team", response_model=dict)
def invite_by_team(
    meeting_id: int,
    payload: InviteByTeamRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi họp")

    added = 0
    staffs = db.query(Staff).filter(Staff.team_id == payload.team_id).all()
    for s in staffs:
        exists = db.query(MeetingInvitation).filter(
            MeetingInvitation.meeting_id == meeting_id,
            MeetingInvitation.staff_id == s.id
        ).first()
        if not exists:
            db.add(MeetingInvitation(meeting_id=meeting_id, staff_id=s.id))
            added += 1

    if payload.include_trainees:
        trainees = db.query(Trainee).filter(Trainee.team_id == payload.team_id).all()
        for t in trainees:
            exists = db.query(MeetingInvitation).filter(
                MeetingInvitation.meeting_id == meeting_id,
                MeetingInvitation.trainee_id == t.id
            ).first()
            if not exists:
                db.add(MeetingInvitation(meeting_id=meeting_id, trainee_id=t.id))
                added += 1

    db.commit()
    return {"message": f"Đã mời {added} người từ biệt đội"}


@router.patch("/{meeting_id}/attendance", response_model=dict)
def update_attendance(
    meeting_id: int,
    payload: AttendanceUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Bulk update attendance status"""
    updated = 0
    for item in payload.invitations:
        inv_id = item.get("id")
        new_status = item.get("status")
        note = item.get("note")

        inv = db.query(MeetingInvitation).filter(
            MeetingInvitation.id == inv_id,
            MeetingInvitation.meeting_id == meeting_id
        ).first()
        if inv and new_status:
            inv.status = new_status
            if note:
                inv.note = note
            updated += 1

    db.commit()
    return {"message": f"Đã cập nhật điểm danh cho {updated} người"}


@router.delete("/{meeting_id}/invitations/{invitation_id}")
def remove_invitation(
    meeting_id: int,
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    inv = db.query(MeetingInvitation).filter(
        MeetingInvitation.id == invitation_id,
        MeetingInvitation.meeting_id == meeting_id,
    ).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy lời mời")
    db.delete(inv)
    db.commit()
    return {"message": "Đã xoá lời mời"}
