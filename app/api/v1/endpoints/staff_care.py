"""
app/api/v1/endpoints/staff_care.py
Quản lý buổi chăm chuyên viên BĐS.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import extract
from typing import Optional
from datetime import datetime

from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    StaffCareSession, StaffCareChecklist,
    Staff, User, StaffActivityLevel
)

router = APIRouter()

# ─── Kịch bản câu hỏi theo trạng thái (từ file Excel) ───────────────────────
QUESTION_TEMPLATES = {
    "focused_100": [
        {"topic": "đăng_tin",  "question": "Đợt này anh/chị chăm nhiều khách không?"},
        {"topic": "đăng_tin",  "question": "Đăng tin trên các nền tảng nào?"},
        {"topic": "đăng_tin",  "question": "Mỗi ngày đăng bao nhiêu tin?"},
        {"topic": "đăng_tin",  "question": "Có đăng web không? Đăng trang nào? Mỗi ngày bao nhiêu tin? Đăng vào khung giờ như thế nào?"},
        {"topic": "đăng_tin",  "question": "Đăng trên alonhadat có up lại tin không? Đợt này web alo thắt chặt nên không được đăng trùng tin."},
        {"topic": "video",     "question": "Em thấy đợt này anh/chị đang tìm hiểu đăng thêm mảng video ngắn từ ghép các ảnh để tạo video?"},
        {"topic": "video",     "question": "Mảng video thì các anh chị phòng mình hoạt động nhiều — các Đầu chủ quay video thì chuyên nghiệp rồi."},
        {"topic": "khách",     "question": "Mỗi tuần dẫn được bao nhiêu khách?"},
        {"topic": "bán_hàng",  "question": "Đang tập trung bán phân khúc nào?"},
    ],
    "not_focused": [
        {"topic": "bán_hàng",  "question": "Đợt này anh/chị có tập trung bán hàng không? Đăng tin đều không?"},
        {"topic": "khách",     "question": "Chăm nhiều khách không? Mỗi tuần dẫn được bao nhiêu khách?"},
        {"topic": "bán_hàng",  "question": "Đang tập trung bán phân khúc nào?"},
        {"topic": "đăng_tin",  "question": "Đăng tin trên nền tảng nào?"},
        {"topic": "đăng_tin",  "question": "Có đăng web không? Đăng trang nào? Mỗi ngày bao nhiêu tin? Đăng vào khung giờ như thế nào?"},
        {"topic": "đăng_tin",  "question": "Đăng trên alonhadat có up lại tin không?"},
        {"topic": "video",     "question": "Em thấy đợt này các anh/chị đang tìm hiểu đăng thêm mảng video ngắn từ ghép các ảnh để tạo video?"},
        {"topic": "bán_hàng",  "question": "Đợt này anh chị có tập trung đăng tin bán hàng không?"},
        {"topic": "khảo_sát",  "question": "Có đi khảo sát nhà để đăng tin không?"},
        {"topic": "đăng_tin",  "question": "Mỗi ngày đăng được bao nhiêu tin? Đăng trên nền tảng nào?"},
        {"topic": "bán_hàng",  "question": "Bán hàng tập trung vào phân khúc nào?"},
    ],
    "inactive": [
        {"topic": "bán_hàng",  "question": "Đợt này anh/chị có tập trung bán hàng không?"},
        {"topic": "bán_hàng",  "question": "Anh/chị bận công việc gì hay sao?"},
        {"topic": "định_hướng","question": "Hay anh/chị có định hướng khác?"},
        {"topic": "định_hướng","question": "Khi nào anh/chị tập trung em thì AC báo e hỗ trợ và AC có người quen muốn làm BĐS hay nguồn nhà thì giới thiệu AC nhé."},
    ],
}

# ─── Checklist câu hỏi phần CHĂM CV riêng (dùng chung cho mọi trạng thái) ───
CARE_CV_TEMPLATES = [
    {"topic": "khảo_sát",    "question": "Đối tượng cần khảo sát nhà — Phân khúc bán hàng?"},
    {"topic": "đăng_tin",    "question": "Đăng tin các hội nhóm FB — 1 ngày bao nhiêu tin, 1 tuần bao nhiêu tin?"},
    {"topic": "video",       "question": "Đăng video lên reels — 1 tuần có bao nhiêu video trên reels FB?"},
    {"topic": "video",       "question": "Đăng video zalo cá nhân, zalo video?"},
    {"topic": "video",       "question": "Đăng trên TikTok — links TikTok các chuyên viên, 1 tuần lên đc bao nhiêu video?"},
    {"topic": "đăng_tin",    "question": "Đăng tin trên web — alonhadat, batdongsan, chotot — đăng bao nhiêu tin trên 1 tuần?"},
    {"topic": "quảng_cáo",   "question": "Quảng cáo market — Chạy bao nhiêu nhà trong 1 tuần, ngân sách bao nhiêu?"},
    {"topic": "quảng_cáo",   "question": "Quảng cáo FB — Tạo các trang page, 1 tuần chạy bao nhiêu chiến lược (nhà), ngân sách bao nhiêu 1 ngày, 1 tuần?"},
]


# ─── List sessions ────────────────────────────────────────────────────────────
@router.get("/{staff_id}/care-sessions", response_model=dict)
def list_care_sessions(
    staff_id: int,
    page:     int           = Query(1, ge=1),
    size:     int           = Query(10, ge=1, le=50),
    year:     Optional[int] = None,
    month:    Optional[int] = None,
    quarter:  Optional[int] = None,
    activity_level: Optional[str] = None,
    db:       Session       = Depends(get_db),
    current_user: User      = Depends(get_current_active_user),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    q = db.query(StaffCareSession).filter(StaffCareSession.staff_id == staff_id)

    if activity_level:
        q = q.filter(StaffCareSession.activity_level == activity_level)
    if year:
        q = q.filter(extract("year", StaffCareSession.care_date) == year)
    if quarter:
        sm = (quarter - 1) * 3 + 1
        q  = q.filter(
            extract("month", StaffCareSession.care_date) >= sm,
            extract("month", StaffCareSession.care_date) <= sm + 2,
        )
    elif month:
        q = q.filter(extract("month", StaffCareSession.care_date) == month)

    total = q.count()
    items = (
        q.options(
            joinedload(StaffCareSession.cared_by),
            joinedload(StaffCareSession.checklist),
        )
        .order_by(StaffCareSession.care_date.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    return {
        "total": total,
        "pages": (total + size - 1) // size,
        "page":  page,
        "items": [_serialize_session(s) for s in items],
    }


# ─── Get question templates ───────────────────────────────────────────────────
@router.get("/care-templates/{activity_level}", response_model=dict)
def get_templates(
    activity_level: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    items = (
        db.query(CareQuestionTemplate)
        .filter(
            CareQuestionTemplate.activity_level == activity_level,
            CareQuestionTemplate.is_active == True,
        )
        .order_by(CareQuestionTemplate.sort_order)
        .all()
    )
    return {
        "questions": [
            {"topic": t.topic, "question": t.question}
            for t in items
        ]
    }


# ─── Create session ───────────────────────────────────────────────────────────
@router.post("/{staff_id}/care-sessions", response_model=dict, status_code=201)
def create_care_session(
    staff_id: int,
    payload:  dict,
    db:       Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Không tìm thấy chuyên viên")

    session = StaffCareSession(
        staff_id         = staff_id,
        cared_by_user_id = current_user.id,
        activity_level   = payload["activity_level"],
        summary_note     = payload.get("summary_note", ""),
        next_action      = payload.get("next_action", ""),
        care_date        = datetime.utcnow(),
    )
    db.add(session)
    db.flush()

    # Lưu checklist items
    for item in payload.get("checklist", []):
        cl = StaffCareChecklist(
            session_id = session.id,
            question   = item["question"],
            answer     = item.get("answer", ""),
            is_asked   = item.get("is_asked", False),
            topic      = item.get("topic", ""),
        )
        db.add(cl)

    db.commit()
    db.refresh(session)
    return {"id": session.id, "message": "Đã lưu buổi chăm CV"}


# ─── Update session ───────────────────────────────────────────────────────────
@router.patch("/{staff_id}/care-sessions/{session_id}", response_model=dict)
def update_care_session(
    staff_id:   int,
    session_id: int,
    payload:    dict,
    db:         Session = Depends(get_db),
    current_user: User  = Depends(get_current_active_user),
):
    session = db.query(StaffCareSession).filter(
        StaffCareSession.id == session_id,
        StaffCareSession.staff_id == staff_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy")

    for field in ("activity_level", "summary_note", "next_action"):
        if field in payload:
            setattr(session, field, payload[field])

    # Update checklist items nếu có
    for item in payload.get("checklist", []):
        if "id" in item:
            cl = db.query(StaffCareChecklist).filter(StaffCareChecklist.id == item["id"]).first()
            if cl:
                cl.is_asked = item.get("is_asked", cl.is_asked)
                cl.answer   = item.get("answer", cl.answer)

    db.commit()
    return {"message": "Đã cập nhật"}


# ─── Delete session ───────────────────────────────────────────────────────────
@router.delete("/{staff_id}/care-sessions/{session_id}")
def delete_care_session(
    staff_id:   int,
    session_id: int,
    db:         Session = Depends(get_db),
    current_user: User  = Depends(get_current_active_user),
):
    session = db.query(StaffCareSession).filter(
        StaffCareSession.id == session_id,
        StaffCareSession.staff_id == staff_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy")
    db.delete(session)
    db.commit()
    return {"message": "Đã xoá buổi chăm"}


# ─── Helper ───────────────────────────────────────────────────────────────────
def _serialize_session(s: StaffCareSession) -> dict:
    return {
        "id":             s.id,
        "activity_level": s.activity_level,
        "summary_note":   s.summary_note,
        "next_action":    s.next_action,
        "care_date":      s.care_date,
        "cared_by": {
            "id":        s.cared_by.id,
            "full_name": s.cared_by.full_name,
        } if s.cared_by else None,
        "checklist": [
            {
                "id":       c.id,
                "topic":    c.topic,
                "question": c.question,
                "answer":   c.answer,
                "is_asked": c.is_asked,
            } for c in (s.checklist or [])
        ],
        "asked_count":  sum(1 for c in s.checklist if c.is_asked),
        "total_count":  len(s.checklist),
    }