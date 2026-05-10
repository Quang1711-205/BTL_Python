# app/api/v1/endpoints/care_templates.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import CareQuestionTemplate, User

router = APIRouter()

ALLOWED = ("admin", "manager")

# ── List (dùng cho cả UI admin lẫn CareModal) ────────────────────────────────
@router.get("", response_model=dict)
def list_templates(
    activity_level: str | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(CareQuestionTemplate)
    if activity_level:
        q = q.filter(CareQuestionTemplate.activity_level == activity_level)
    if is_active is not None:
        q = q.filter(CareQuestionTemplate.is_active == is_active)
    items = q.order_by(
        CareQuestionTemplate.activity_level,
        CareQuestionTemplate.sort_order
    ).all()
    return {"items": [_s(t) for t in items], "total": len(items)}


# ── Create ────────────────────────────────────────────────────────────────────
@router.post("", response_model=dict, status_code=201)
def create_template(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ALLOWED:
        raise HTTPException(403, "Không có quyền")
    t = CareQuestionTemplate(
        activity_level = payload["activity_level"],
        topic          = payload["topic"],
        question       = payload["question"],
        sort_order     = payload.get("sort_order", 0),
        is_active      = payload.get("is_active", True),
    )
    db.add(t); db.commit(); db.refresh(t)
    return {"id": t.id, "message": "Đã thêm câu hỏi"}


# ── Update ────────────────────────────────────────────────────────────────────
@router.patch("/{tid}", response_model=dict)
def update_template(
    tid: int, payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ALLOWED:
        raise HTTPException(403, "Không có quyền")
    t = db.query(CareQuestionTemplate).filter(CareQuestionTemplate.id == tid).first()
    if not t: raise HTTPException(404, "Không tìm thấy")
    for f in ("activity_level", "topic", "question", "sort_order", "is_active"):
        if f in payload: setattr(t, f, payload[f])
    db.commit()
    return {"message": "Đã cập nhật"}


# ── Delete ────────────────────────────────────────────────────────────────────
@router.delete("/{tid}")
def delete_template(
    tid: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ALLOWED:
        raise HTTPException(403, "Không có quyền")
    t = db.query(CareQuestionTemplate).filter(CareQuestionTemplate.id == tid).first()
    if not t: raise HTTPException(404, "Không tìm thấy")
    db.delete(t); db.commit()
    return {"message": "Đã xoá"}


def _s(t): return {
    "id": t.id, "activity_level": t.activity_level,
    "topic": t.topic, "question": t.question,
    "sort_order": t.sort_order, "is_active": t.is_active,
}