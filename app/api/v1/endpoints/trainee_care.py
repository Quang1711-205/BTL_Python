"""
app/api/v1/endpoints/trainee_care.py
─────────────────────────────────────────────────────────────────────────────
Module "Chăm học viên" — quản lý 6 KPI để học viên đủ điều kiện chuyển CV.

Luồng nghiệp vụ:
  1. Tạo Trainee → auto khởi tạo 6 KPI records (status=pending)
  2. Đội trưởng/Admin vào trang Trainee → xem progress card 6 KPI
  3. Tick từng KPI khi học viên hoàn thành → PATCH /kpi/{kpi_key}
  4. Khi đủ 6/6 → system tự set trainee.ready_to_convert = True
  5. Hiện nút "Chuyển CV" nổi bật → gọi API convert đã có sẵn
─────────────────────────────────────────────────────────────────────────────
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import datetime

from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Trainee, User,
    TraineeCareSession, TraineeCareKPIUpdate, TraineeKPIProgress,
    TraineeCareKPI, TraineeCareKPIStatus,
    KPI_METADATA,
)

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def _get_trainee_or_404(trainee_id: int, db: Session):
    t = db.query(Trainee).filter(Trainee.id == trainee_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Không tìm thấy học viên")
    return t


def _ensure_kpi_initialized(trainee_id: int, db: Session):
    """
    Đảm bảo 6 KPI records tồn tại cho trainee này.
    Gọi sau khi tạo Trainee mới hoặc khi lần đầu truy cập KPI của trainee.
    """
    existing_keys = {
        row.kpi_key
        for row in db.query(TraineeKPIProgress.kpi_key)
                     .filter(TraineeKPIProgress.trainee_id == trainee_id)
                     .all()
    }
    created = False
    for kpi in TraineeCareKPI:
        if kpi not in existing_keys:
            db.add(TraineeKPIProgress(
                trainee_id=trainee_id,
                kpi_key=kpi,
                status=TraineeCareKPIStatus.pending,
            ))
            created = True
    if created:
        db.commit()


def _check_and_update_ready_to_convert(trainee_id: int, db: Session) -> bool:
    """
    Kiểm tra tất cả 6 KPI đã completed chưa.
    Nếu có → set trainee.ready_to_convert = True.
    Return True nếu đủ điều kiện.
    """
    kpi_records = db.query(TraineeKPIProgress).filter(
        TraineeKPIProgress.trainee_id == trainee_id
    ).all()

    # Phải có đủ 6 KPI và tất cả completed
    if len(kpi_records) < 6:
        return False

    all_completed = all(k.status == TraineeCareKPIStatus.completed for k in kpi_records)

    trainee = db.query(Trainee).filter(Trainee.id == trainee_id).first()
    if trainee and trainee.ready_to_convert != all_completed:
        trainee.ready_to_convert = all_completed
        db.commit()

    return all_completed


def _serialize_kpi(kp: TraineeKPIProgress) -> dict:
    meta = KPI_METADATA.get(kp.kpi_key, {})
    return {
        "id":           kp.id,
        "kpi_key":      kp.kpi_key,
        "label":        meta.get("label", kp.kpi_key),
        "description":  meta.get("description", ""),
        "icon":         meta.get("icon", ""),
        "value_hint":   meta.get("value_hint", ""),
        "status":       kp.status,
        "value":        kp.value,
        "note":         kp.note,
        "completed_at": kp.completed_at,
        "updated_at":   kp.updated_at,
        "updated_by":   {
            "id":        kp.updated_by.id,
            "full_name": kp.updated_by.full_name,
        } if kp.updated_by else None,
    }


def _serialize_session(s: TraineeCareSession) -> dict:
    return {
        "id":             s.id,
        "trainee_id":     s.trainee_id,
        "care_date":      s.care_date,
        "contact_channel": s.contact_channel,
        "summary_note":   s.summary_note,
        "next_action":    s.next_action,
        "cared_by": {
            "id":        s.cared_by.id,
            "full_name": s.cared_by.full_name,
        } if s.cared_by else None,
        "kpi_updates": [
            {
                "kpi_key":    u.kpi_key,
                "old_status": u.old_status,
                "new_status": u.new_status,
                "note":       u.note,
            } for u in (s.kpi_updates or [])
        ],
        "created_at": s.created_at,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 1. KPI PROGRESS — Xem & cập nhật 6 KPI của 1 học viên
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{trainee_id}/kpi", response_model=dict)
def get_trainee_kpi(
    trainee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Trả về progress card 6 KPI của học viên.
    Dùng để render UI checklist có progress bar.
    Auto khởi tạo KPI records nếu chưa có.
    """
    trainee = _get_trainee_or_404(trainee_id, db)
    _ensure_kpi_initialized(trainee_id, db)

    kpi_records = db.query(TraineeKPIProgress).options(
        joinedload(TraineeKPIProgress.updated_by)
    ).filter(TraineeKPIProgress.trainee_id == trainee_id).all()

    # Sắp xếp theo thứ tự KPI enum
    kpi_order = list(TraineeCareKPI)
    kpi_records.sort(key=lambda x: kpi_order.index(x.kpi_key))

    completed_count = sum(1 for k in kpi_records if k.status == TraineeCareKPIStatus.completed)
    total_count     = len(kpi_records)

    return {
        "trainee_id":        trainee_id,
        "trainee_name":      trainee.fullname,
        "ready_to_convert":  trainee.ready_to_convert,
        "completed_count":   completed_count,
        "total_count":       total_count,
        "progress_percent":  round(completed_count / total_count * 100) if total_count else 0,
        "kpis":              [_serialize_kpi(k) for k in kpi_records],
        # Gợi ý nút "Chuyển CV" nếu đủ điều kiện
        "can_convert":       completed_count == total_count,
    }


@router.patch("/{trainee_id}/kpi/{kpi_key}", response_model=dict)
def update_single_kpi(
    trainee_id: int,
    kpi_key:    TraineeCareKPI,
    payload:    dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Cập nhật 1 KPI cụ thể.
    payload: { status, value, note }

    BA note:
    - Đây là action chính khi đội trưởng tick vào checklist
    - Tự động check ready_to_convert sau mỗi lần cập nhật
    - Không cần tạo care session — dùng cho quick update từ UI
    - Nếu muốn log đầy đủ → dùng care session bên dưới
    """
    _get_trainee_or_404(trainee_id, db)
    _ensure_kpi_initialized(trainee_id, db)

    kp = db.query(TraineeKPIProgress).filter(
        TraineeKPIProgress.trainee_id == trainee_id,
        TraineeKPIProgress.kpi_key   == kpi_key,
    ).first()

    if not kp:
        raise HTTPException(status_code=404, detail=f"KPI {kpi_key} không tồn tại")

    new_status = payload.get("status")
    old_status = kp.status

    if new_status:
        kp.status = new_status
        # Ghi nhận thời điểm hoàn thành
        if new_status == TraineeCareKPIStatus.completed and not kp.completed_at:
            kp.completed_at = datetime.utcnow()
        elif new_status != TraineeCareKPIStatus.completed:
            kp.completed_at = None  # Reset nếu uncomplete

    if "value" in payload:
        kp.value = payload["value"]
    if "note" in payload:
        kp.note = payload["note"]

    kp.updated_by_user_id = current_user.id
    kp.updated_at          = datetime.utcnow()
    db.commit()

    # Kiểm tra và cập nhật ready_to_convert
    is_ready = _check_and_update_ready_to_convert(trainee_id, db)

    return {
        "message":          f"Đã cập nhật KPI '{kpi_key}'",
        "kpi_key":          kpi_key,
        "old_status":       old_status,
        "new_status":       kp.status,
        "ready_to_convert": is_ready,
        # Thông báo nổi bật nếu vừa đủ điều kiện
        "alert":            "🎉 Học viên đã hoàn thành đủ 6 KPI! Có thể chuyển CV ngay." if is_ready else None,
    }


@router.post("/{trainee_id}/kpi/bulk", response_model=dict)
def bulk_update_kpi(
    trainee_id: int,
    payload:    dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Cập nhật nhiều KPI cùng lúc.
    payload: { updates: [{ kpi_key, status, value, note }] }

    Dùng khi admin nhập kết quả từ Excel (batch import).
    """
    _get_trainee_or_404(trainee_id, db)
    _ensure_kpi_initialized(trainee_id, db)

    updates    = payload.get("updates", [])
    updated    = 0
    failed     = []

    for item in updates:
        kpi_key    = item.get("kpi_key")
        new_status = item.get("status")

        kp = db.query(TraineeKPIProgress).filter(
            TraineeKPIProgress.trainee_id == trainee_id,
            TraineeKPIProgress.kpi_key   == kpi_key,
        ).first()

        if not kp:
            failed.append(kpi_key)
            continue

        if new_status:
            kp.status = new_status
            if new_status == TraineeCareKPIStatus.completed and not kp.completed_at:
                kp.completed_at = datetime.utcnow()
        if "value" in item:
            kp.value = item["value"]
        if "note" in item:
            kp.note = item["note"]

        kp.updated_by_user_id = current_user.id
        kp.updated_at          = datetime.utcnow()
        updated += 1

    db.commit()
    is_ready = _check_and_update_ready_to_convert(trainee_id, db)

    return {
        "message":          f"Đã cập nhật {updated} KPI",
        "failed":           failed,
        "ready_to_convert": is_ready,
        "alert":            "🎉 Học viên đã hoàn thành đủ 6 KPI! Có thể chuyển CV ngay." if is_ready else None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. CARE SESSIONS — Log buổi chăm học viên
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{trainee_id}/care-sessions", response_model=dict)
def list_care_sessions(
    trainee_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Lịch sử các buổi chăm của 1 học viên — dùng để review timeline."""
    _get_trainee_or_404(trainee_id, db)

    q = db.query(TraineeCareSession).filter(
        TraineeCareSession.trainee_id == trainee_id
    )
    total = q.count()
    items = q.options(
        joinedload(TraineeCareSession.cared_by),
        joinedload(TraineeCareSession.kpi_updates),
    ).order_by(TraineeCareSession.care_date.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "total": total,
        "page":  page,
        "pages": (total + size - 1) // size,
        "items": [_serialize_session(s) for s in items],
    }


@router.post("/{trainee_id}/care-sessions", response_model=dict, status_code=201)
def create_care_session(
    trainee_id: int,
    payload:    dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Tạo buổi chăm học viên — có thể kèm cập nhật KPI trong cùng 1 request.

    payload:
    {
        "contact_channel": "zalo",
        "summary_note": "Học viên đã thi đạt 86 điểm",
        "next_action": "Nhắc lịch gặp Chủ tịch tuần tới",
        "kpi_updates": [
            { "kpi_key": "exam", "status": "completed", "value": "86/100", "note": "" }
        ]
    }
    """
    _get_trainee_or_404(trainee_id, db)
    _ensure_kpi_initialized(trainee_id, db)

    # Tạo session
    session = TraineeCareSession(
        trainee_id        = trainee_id,
        cared_by_user_id  = current_user.id,
        care_date         = datetime.utcnow(),
        contact_channel   = payload.get("contact_channel"),
        summary_note      = payload.get("summary_note", ""),
        next_action       = payload.get("next_action", ""),
    )
    db.add(session)
    db.flush()

    # Xử lý KPI updates trong session này
    kpi_updates_payload = payload.get("kpi_updates", [])
    for item in kpi_updates_payload:
        kpi_key    = item.get("kpi_key")
        new_status = item.get("status")

        if not kpi_key or not new_status:
            continue

        # Lấy KPI record hiện tại
        kp = db.query(TraineeKPIProgress).filter(
            TraineeKPIProgress.trainee_id == trainee_id,
            TraineeKPIProgress.kpi_key   == kpi_key,
        ).first()

        if not kp:
            continue

        old_status = kp.status

        # Log update
        kpi_update = TraineeCareKPIUpdate(
            session_id  = session.id,
            kpi_key     = kpi_key,
            old_status  = old_status,
            new_status  = new_status,
            note        = item.get("note", ""),
        )
        db.add(kpi_update)

        # Cập nhật KPI thực tế
        kp.status = new_status
        if new_status == TraineeCareKPIStatus.completed and not kp.completed_at:
            kp.completed_at = datetime.utcnow()
        if "value" in item:
            kp.value = item["value"]

        kp.updated_by_user_id = current_user.id
        kp.updated_at          = datetime.utcnow()

    db.commit()

    # Check ready_to_convert sau khi update
    is_ready = _check_and_update_ready_to_convert(trainee_id, db)

    return {
        "session_id":       session.id,
        "message":          "Đã lưu buổi chăm học viên",
        "kpi_updated_count": len(kpi_updates_payload),
        "ready_to_convert": is_ready,
        "alert":            "🎉 Học viên đã hoàn thành đủ 6 KPI! Có thể chuyển CV ngay." if is_ready else None,
    }


@router.delete("/{trainee_id}/care-sessions/{session_id}")
def delete_care_session(
    trainee_id: int,
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    session = db.query(TraineeCareSession).filter(
        TraineeCareSession.id         == session_id,
        TraineeCareSession.trainee_id == trainee_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi chăm")

    db.delete(session)
    db.commit()
    return {"message": "Đã xoá buổi chăm"}


# ─────────────────────────────────────────────────────────────────────────────
# 3. READY-TO-CONVERT LIST — Danh sách học viên đủ điều kiện chuyển CV
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/ready-to-convert", response_model=dict)
def list_ready_to_convert(
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Dashboard widget: danh sách học viên đã đủ 6 KPI nhưng chưa được chuyển CV.
    Dùng để nhắc nhở đội trưởng/admin xử lý.
    """
    q = db.query(Trainee).options(
        joinedload(Trainee.team),
        joinedload(Trainee.course),
    ).filter(
        Trainee.ready_to_convert       == True,
        Trainee.converted_to_staff_id  == None,  # Chưa chuyển
    )
    if team_id:
        q = q.filter(Trainee.team_id == team_id)

    trainees = q.order_by(Trainee.fullname).all()

    return {
        "total": len(trainees),
        "items": [
            {
                "id":           t.id,
                "code":         t.code,
                "fullname":     t.fullname,
                "phone":        t.phone,
                "team":         {"id": t.team.id, "name": t.team.name} if t.team else None,
                "course":       {"id": t.course.id, "code": t.course.code, "name": t.course.name} if t.course else None,
                "exam_score":   t.exam_score,
                "start_date":   t.start_date,
            } for t in trainees
        ],
    }