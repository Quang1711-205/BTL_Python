from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from datetime import datetime
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import Staff, StaffQA, StaffStatusHistory, Status, Team, User, QADirection
from app.schemas.staff import (
    StaffCreate, StaffUpdate, StaffStatusUpdate,
    StaffResponse, StaffListResponse, StaffStatusHistoryResponse
)
from sqlalchemy import extract, func

router = APIRouter()


def _auto_code(db: Session) -> str:
    count = db.query(Staff).count()
    return f"CV{str(count + 1).zfill(4)}"


@router.get("", response_model=dict)
def list_staffs(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    team_id: Optional[int] = None,
    status_id: Optional[int] = None,
    is_active: Optional[bool] = None,   # True = chưa nghỉ, False = đã nghỉ
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Staff).options(
        joinedload(Staff.team), joinedload(Staff.status)
    )

    if search:
        like = f"%{search}%"
        q = q.filter(
            Staff.fullname.ilike(like) |
            Staff.phone.ilike(like) |
            Staff.email.ilike(like) |
            Staff.code.ilike(like)
        )
    if team_id:
        q = q.filter(Staff.team_id == team_id)
    if status_id:
        q = q.filter(Staff.status_id == status_id)
    if is_active is True:
        q = q.filter(Staff.date_left.is_(None))
    elif is_active is False:
        q = q.filter(Staff.date_left.isnot(None))

    total = q.count()
    items = q.order_by(Staff.fullname).offset((page - 1) * size).limit(size).all()

    return {
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size,
        "items": [
            {
                "id": s.id, "code": s.code, "fullname": s.fullname,
                "phone": s.phone, "email": s.email,
                "date_joined": s.date_joined, "date_left": s.date_left,
                "team": {"id": s.team.id, "name": s.team.name} if s.team else None,
                "status": {"id": s.status.id, "name": s.status.name, "color": s.status.color} if s.status else None,
            } for s in items
        ],
    }


@router.get("/{staff_id}/qas", response_model=dict)
def list_qas(
    staff_id: int,
    page:      int            = Query(1, ge=1),
    size:      int            = Query(20, ge=1, le=100),
    # filter
    year:      Optional[int]  = None,
    month:     Optional[int]  = None,
    quarter:   Optional[int]  = None,   # 1-4
    direction: Optional[str]  = None,   # staff_asks | client_asks
    has_answer: Optional[bool]= None,   # True = đã trả lời, False = chưa
    db:        Session        = Depends(get_db),
    current_user: User        = Depends(get_current_active_user),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")
 
    q = db.query(StaffQA).filter(StaffQA.staff_id == staff_id)
 
    if direction:
        q = q.filter(StaffQA.direction == direction)
    if has_answer is True:
        q = q.filter(StaffQA.answer.isnot(None))
    if has_answer is False:
        q = q.filter(StaffQA.answer.is_(None))
    if year:
        q = q.filter(extract("year", StaffQA.created_at) == year)
    if quarter:
        # Q1=1-3, Q2=4-6, Q3=7-9, Q4=10-12
        start_month = (quarter - 1) * 3 + 1
        end_month   = start_month + 2
        q = q.filter(
            extract("month", StaffQA.created_at) >= start_month,
            extract("month", StaffQA.created_at) <= end_month,
        )
    elif month:
        q = q.filter(extract("month", StaffQA.created_at) == month)
 
    total = q.count()
 
    # Summary counts (không bị ảnh hưởng bởi pagination)
    total_answered   = db.query(StaffQA).filter(StaffQA.staff_id == staff_id, StaffQA.answer.isnot(None)).count()
    total_unanswered = db.query(StaffQA).filter(StaffQA.staff_id == staff_id, StaffQA.answer.is_(None)).count()
 
    items = (
        q.order_by(StaffQA.created_at.desc())
         .offset((page - 1) * size)
         .limit(size)
         .all()
    )
 
    return {
        "total":           total,
        "total_answered":  total_answered,
        "total_unanswered":total_unanswered,
        "page":  page,
        "size":  size,
        "pages": (total + size - 1) // size,
        "items": [_serialize(qa) for qa in items],
    }


@router.post("", response_model=dict, status_code=201)
def create_staff(
    payload: StaffCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    code = payload.code or _auto_code(db)
    existing = db.query(Staff).filter(Staff.code == code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Mã chuyên viên đã tồn tại")

    data = payload.model_dump(exclude={"code"})
    staff = Staff(**data, code=code)
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return {"id": staff.id, "code": staff.code, "fullname": staff.fullname, "message": "Tạo chuyên viên thành công"}

@router.post("/{staff_id}/qas", response_model=dict, status_code=201)
def create_qa(
    staff_id: int,
    payload:  dict,
    db:       Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")
 
    qa = StaffQA(
        staff_id   = staff_id,
        direction  = payload.get("direction", QADirection.client_asks),
        asker_name = payload.get("asker_name", ""),
        question   = payload["question"],
        answer     = payload.get("answer"),
        answered_at= datetime.utcnow() if payload.get("answer") else None,
        topic      = payload.get("topic"),
        note       = payload.get("note"),
    )
    db.add(qa)
    db.commit()
    db.refresh(qa)
    return {"id": qa.id, "message": "Đã thêm Q&A"}

@router.get("/{staff_id}", response_model=dict)
def get_staff(
    staff_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    staff = db.query(Staff).options(
        joinedload(Staff.team), joinedload(Staff.status)
    ).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    return {
        "id": staff.id, "code": staff.code, "fullname": staff.fullname,
        "phone": staff.phone, "email": staff.email,
        "id_card": staff.id_card, "date_of_birth": staff.date_of_birth,
        "address": staff.address, "avatar_url": staff.avatar_url,
        "date_joined": staff.date_joined, "date_left": staff.date_left,
        "note": staff.note, "created_at": staff.created_at,
        "team": {"id": staff.team.id, "name": staff.team.name, "code": staff.team.code} if staff.team else None,
        "status": {"id": staff.status.id, "name": staff.status.name, "color": staff.status.color} if staff.status else None,
        "last_status_change": staff.last_status_change,
    }


@router.put("/{staff_id}", response_model=dict)
def update_staff(
    staff_id: int,
    payload: StaffUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr", "team_leader"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(staff, field, value)
    db.commit()
    db.refresh(staff)
    return {"message": "Cập nhật thành công", "id": staff.id}


@router.patch("/{staff_id}/status", response_model=dict)
def update_staff_status(
    staff_id: int,
    payload: StaffStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr", "team_leader"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    new_status = db.query(Status).filter(Status.id == payload.status_id).first()
    if not new_status:
        raise HTTPException(status_code=404, detail="Không tìm thấy trạng thái")

    # Record history
    history = StaffStatusHistory(
        staff_id=staff_id,
        old_status_id=staff.status_id,
        new_status_id=payload.status_id,
        note=payload.note,
        changed_by_user_id=current_user.id,
    )
    db.add(history)

    staff.status_id = payload.status_id
    staff.last_status_change = datetime.utcnow()
    db.commit()
    return {"message": f"Đã cập nhật trạng thái sang '{new_status.name}'"}

@router.patch("/{staff_id}/qas/{qa_id}", response_model=dict)
def update_qa(
    staff_id: int,
    qa_id:    int,
    payload:  dict,
    db:       Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    qa = db.query(StaffQA).filter(
        StaffQA.id == qa_id, StaffQA.staff_id == staff_id
    ).first()
    if not qa:
        raise HTTPException(status_code=404, detail="Không tìm thấy")
 
    for field in ("direction", "asker_name", "question", "topic", "note"):
        if field in payload:
            setattr(qa, field, payload[field])
 
    if "answer" in payload:
        qa.answer = payload["answer"]
        qa.answered_at = datetime.utcnow() if payload["answer"] else None
 
    db.commit()
    return {"message": "Đã cập nhật"}

@router.get("/{staff_id}/status-history", response_model=list)
def get_staff_status_history(
    staff_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    histories = db.query(StaffStatusHistory).options(
        joinedload(StaffStatusHistory.old_status),
        joinedload(StaffStatusHistory.new_status),
        joinedload(StaffStatusHistory.changed_by),
    ).filter(StaffStatusHistory.staff_id == staff_id).order_by(
        StaffStatusHistory.changed_at.desc()
    ).all()

    return [
        {
            "id": h.id,
            "old_status": {"id": h.old_status.id, "name": h.old_status.name} if h.old_status else None,
            "new_status": {"id": h.new_status.id, "name": h.new_status.name} if h.new_status else None,
            "changed_at": h.changed_at,
            "note": h.note,
            "changed_by": {"id": h.changed_by.id, "full_name": h.changed_by.full_name} if h.changed_by else None,
        } for h in histories
    ]


@router.delete("/{staff_id}")
def delete_staff(
    staff_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    db.delete(staff)
    db.commit()
    return {"message": "Đã xoá chuyên viên"}

@router.delete("/{staff_id}/qas/{qa_id}")
def delete_qa(
    staff_id: int,
    qa_id:    int,
    db:       Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    qa = db.query(StaffQA).filter(
        StaffQA.id == qa_id, StaffQA.staff_id == staff_id
    ).first()
    if not qa:
        raise HTTPException(status_code=404, detail="Không tìm thấy")
    db.delete(qa)
    db.commit()
    return {"message": "Đã xoá"}
 
 
# ─── Helper ───────────────────────────────────────────────────────────────────
 
def _serialize(qa: StaffQA) -> dict:
    return {
        "id":          qa.id,
        "direction":   qa.direction,
        "asker_name":  qa.asker_name,
        "question":    qa.question,
        "answer":      qa.answer,
        "answered_at": qa.answered_at,
        "topic":       qa.topic,
        "note":        qa.note,
        "created_at":  qa.created_at,
        "updated_at":  qa.updated_at,
    }
