from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import datetime, date
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import Trainee, TrainingItem, Staff, User
from app.schemas.personnel import (
    TraineeCreate, TraineeUpdate, TraineeConvertToStaff,
    TrainingItemCreate, TrainingItemUpdate
)

router = APIRouter()


def _auto_code(db: Session) -> str:
    count = db.query(Trainee).count()
    return f"HV{str(count + 1).zfill(4)}"


@router.get("", response_model=dict)
def list_trainees(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    team_id: Optional[int] = None,
    status_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Trainee).options(joinedload(Trainee.team), joinedload(Trainee.status))

    if search:
        like = f"%{search}%"
        q = q.filter(Trainee.fullname.ilike(like) | Trainee.phone.ilike(like) | Trainee.code.ilike(like))
    if team_id:
        q = q.filter(Trainee.team_id == team_id)
    if status_id:
        q = q.filter(Trainee.status_id == status_id)

    total = q.count()
    items = q.order_by(Trainee.fullname).offset((page - 1) * size).limit(size).all()

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": [
            {
                "id": t.id, "code": t.code, "fullname": t.fullname,
                "phone": t.phone, "email": t.email,
                "start_date": t.start_date, "expected_end_date": t.expected_end_date,
                "training_program": t.training_program,
                "team": {"id": t.team.id, "name": t.team.name} if t.team else None,
                "status": {"id": t.status.id, "name": t.status.name, "color": t.status.color} if t.status else None,
                "converted_to_staff_id": t.converted_to_staff_id,
            } for t in items
        ],
    }


@router.post("", response_model=dict, status_code=201)
def create_trainee(
    payload: TraineeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    code = payload.code or _auto_code(db)
    data = payload.model_dump(exclude={"code"})
    trainee = Trainee(**data, code=code)
    db.add(trainee)
    db.commit()
    db.refresh(trainee)
    return {"id": trainee.id, "code": trainee.code, "fullname": trainee.fullname}


@router.get("/{trainee_id}", response_model=dict)
def get_trainee(
    trainee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    trainee = db.query(Trainee).options(
        joinedload(Trainee.team), joinedload(Trainee.status),
        joinedload(Trainee.training_items)
    ).filter(Trainee.id == trainee_id).first()
    if not trainee:
        raise HTTPException(status_code=404, detail="Không tìm thấy học viên")

    return {
        "id": trainee.id, "code": trainee.code, "fullname": trainee.fullname,
        "phone": trainee.phone, "email": trainee.email,
        "date_of_birth": trainee.date_of_birth, "address": trainee.address,
        "start_date": trainee.start_date, "expected_end_date": trainee.expected_end_date,
        "training_program": trainee.training_program,
        "note": trainee.note, "created_at": trainee.created_at,
        "team": {"id": trainee.team.id, "name": trainee.team.name} if trainee.team else None,
        "status": {"id": trainee.status.id, "name": trainee.status.name} if trainee.status else None,
        "converted_to_staff_id": trainee.converted_to_staff_id,
        "converted_at": trainee.converted_at,
        "training_items": [
            {
                "id": i.id, "type": i.type, "name": i.name,
                "scheduled_at": i.scheduled_at, "completed_at": i.completed_at,
                "result": i.result, "score": i.score,
            } for i in trainee.training_items
        ],
    }


@router.put("/{trainee_id}", response_model=dict)
def update_trainee(
    trainee_id: int,
    payload: TraineeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    trainee = db.query(Trainee).filter(Trainee.id == trainee_id).first()
    if not trainee:
        raise HTTPException(status_code=404, detail="Không tìm thấy học viên")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(trainee, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.post("/{trainee_id}/convert-to-staff", response_model=dict)
def convert_trainee_to_staff(
    trainee_id: int,
    payload: TraineeConvertToStaff,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    trainee = db.query(Trainee).filter(Trainee.id == trainee_id).first()
    if not trainee:
        raise HTTPException(status_code=404, detail="Không tìm thấy học viên")
    if trainee.converted_to_staff_id:
        raise HTTPException(status_code=400, detail="Học viên đã được chuyển thành chuyên viên")

    count = db.query(Staff).count()
    code = f"CV{str(count + 1).zfill(4)}"

    staff = Staff(
        code=code,
        fullname=trainee.fullname,
        phone=trainee.phone,
        email=trainee.email,
        date_of_birth=trainee.date_of_birth,
        address=trainee.address,
        team_id=payload.team_id or trainee.team_id,
        status_id=payload.status_id,
        date_joined=payload.date_joined or date.today(),
        note=payload.note or f"Chuyển từ học viên {trainee.code}",
        user_id=trainee.user_id,
    )
    db.add(staff)
    db.flush()

    trainee.converted_to_staff_id = staff.id
    trainee.converted_at = datetime.utcnow()
    db.commit()

    return {"message": "Chuyển đổi thành công", "staff_id": staff.id, "staff_code": code}


# Training items

@router.post("/{trainee_id}/training-items", response_model=dict, status_code=201)
def add_training_item(
    trainee_id: int,
    payload: TrainingItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    trainee = db.query(Trainee).filter(Trainee.id == trainee_id).first()
    if not trainee:
        raise HTTPException(status_code=404, detail="Không tìm thấy học viên")

    item = TrainingItem(trainee_id=trainee_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "name": item.name, "message": "Đã thêm"}


@router.patch("/{trainee_id}/training-items/{item_id}", response_model=dict)
def update_training_item(
    trainee_id: int,
    item_id: int,
    payload: TrainingItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    item = db.query(TrainingItem).filter(
        TrainingItem.id == item_id, TrainingItem.trainee_id == trainee_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục học tập")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.patch("/{trainee_id}/training-items/{item_id}/complete", response_model=dict)
def mark_training_item_complete(
    trainee_id: int,
    item_id: int,
    result: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    item = db.query(TrainingItem).filter(
        TrainingItem.id == item_id, TrainingItem.trainee_id == trainee_id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục học tập")

    item.completed_at = datetime.utcnow()
    if result:
        item.result = result
    db.commit()
    return {"message": "Đã đánh dấu hoàn thành"}


from typing import Optional
