from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import Status, User, StatusType
from app.schemas.meeting import StatusCreate, StatusUpdate

router = APIRouter()


@router.get("", response_model=list)
def list_statuses(
    type: Optional[StatusType] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Status)
    if type:
        q = q.filter(Status.type == type)
    if is_active is not None:
        q = q.filter(Status.is_active == is_active)

    return [
        {
            "id": s.id, "code": s.code, "name": s.name,
            "type": s.type, "color": s.color,
            "is_active": s.is_active, "sort_order": s.sort_order,
        }
        for s in q.order_by(Status.type, Status.sort_order).all()
    ]


@router.post("", response_model=dict, status_code=201)
def create_status(
    payload: StatusCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    existing = db.query(Status).filter(Status.code == payload.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Mã trạng thái đã tồn tại")

    s = Status(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "code": s.code, "name": s.name}


@router.put("/{status_id}", response_model=dict)
def update_status(
    status_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    s = db.query(Status).filter(Status.id == status_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Không tìm thấy trạng thái")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(s, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.delete("/{status_id}")
def delete_status(
    status_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Chỉ admin mới có thể xoá trạng thái")

    s = db.query(Status).filter(Status.id == status_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Không tìm thấy trạng thái")

    s.is_active = False
    db.commit()
    return {"message": "Đã vô hiệu hoá trạng thái"}
