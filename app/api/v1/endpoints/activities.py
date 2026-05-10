from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import Reminder, ContactLog, Staff, Trainee, Candidate, User
from app.schemas.meeting import ReminderCreate, ReminderUpdate, ContactLogCreate

router = APIRouter()


# ─── Reminders ───

@router.get("/reminders", response_model=dict)
def list_reminders(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    type: Optional[str] = None,
    is_sent: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Reminder)
    if type:
        q = q.filter(Reminder.type == type)
    if is_sent is not None:
        q = q.filter(Reminder.is_sent == is_sent)

    total = q.count()
    items = q.order_by(Reminder.send_at.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": [
            {
                "id": r.id, "title": r.title, "content": r.content,
                "type": r.type, "target_type": r.target_type,
                "send_at": r.send_at, "is_sent": r.is_sent, "sent_at": r.sent_at,
                "created_at": r.created_at,
            } for r in items
        ],
    }


@router.post("/reminders", response_model=dict, status_code=201)
def create_reminder(
    payload: ReminderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    reminder = Reminder(**payload.model_dump(), created_by_user_id=current_user.id)
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return {"id": reminder.id, "title": reminder.title, "message": "Tạo nhắc nhở thành công"}


@router.get("/reminders/{reminder_id}", response_model=dict)
def get_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    r = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhắc nhở")
    return {
        "id": r.id, "title": r.title, "content": r.content,
        "type": r.type, "target_type": r.target_type,
        "target_ids": r.target_ids, "target_team_ids": r.target_team_ids,
        "send_at": r.send_at, "is_sent": r.is_sent, "sent_at": r.sent_at,
        "created_at": r.created_at,
    }


@router.put("/reminders/{reminder_id}", response_model=dict)
def update_reminder(
    reminder_id: int,
    payload: ReminderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    r = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhắc nhở")
    if r.is_sent:
        raise HTTPException(status_code=400, detail="Không thể sửa nhắc nhở đã gửi")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(r, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.post("/reminders/{reminder_id}/send", response_model=dict)
def mark_reminder_sent(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mark reminder as sent (actual sending logic would be in background task)"""
    r = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhắc nhở")

    r.is_sent = True
    r.sent_at = datetime.utcnow()
    db.commit()
    return {"message": "Đã đánh dấu đã gửi"}


@router.delete("/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    r = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhắc nhở")
    db.delete(r)
    db.commit()
    return {"message": "Đã xoá nhắc nhở"}


# ─── Contact Logs ───

@router.get("/contact-logs", response_model=dict)
def list_contact_logs(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    staff_id: Optional[int] = None,
    trainee_id: Optional[int] = None,
    candidate_id: Optional[int] = None,
    contact_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(ContactLog)

    if staff_id:
        q = q.filter(ContactLog.staff_id == staff_id)
    if trainee_id:
        q = q.filter(ContactLog.trainee_id == trainee_id)
    if candidate_id:
        q = q.filter(ContactLog.candidate_id == candidate_id)
    if contact_type:
        q = q.filter(ContactLog.contact_type == contact_type)

    total = q.count()
    items = q.order_by(ContactLog.contact_date.desc()).offset((page - 1) * size).limit(size).all()

    def person_name(log):
        if log.staff_id:
            s = db.query(Staff).filter(Staff.id == log.staff_id).first()
            return s.fullname if s else None
        if log.trainee_id:
            t = db.query(Trainee).filter(Trainee.id == log.trainee_id).first()
            return t.fullname if t else None
        if log.candidate_id:
            c = db.query(Candidate).filter(Candidate.id == log.candidate_id).first()
            return c.fullname if c else None
        return None

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": [
            {
                "id": l.id,
                "staff_id": l.staff_id, "trainee_id": l.trainee_id, "candidate_id": l.candidate_id,
                "person_name": person_name(l),
                "contact_type": l.contact_type, "contact_date": l.contact_date,
                "content": l.content, "result": l.result, "note": l.note,
                "created_at": l.created_at,
            } for l in items
        ],
    }


@router.post("/contact-logs", response_model=dict, status_code=201)
def create_contact_log(
    payload: ContactLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    log = ContactLog(**payload.model_dump(), created_by_user_id=current_user.id)
    if not log.contact_date:
        log.contact_date = datetime.utcnow()
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"id": log.id, "message": "Đã thêm lịch sử liên hệ"}


@router.delete("/contact-logs/{log_id}")
def delete_contact_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    log = db.query(ContactLog).filter(ContactLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Không tìm thấy log liên hệ")
    db.delete(log)
    db.commit()
    return {"message": "Đã xoá"}
