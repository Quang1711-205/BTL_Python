"""
app/api/v1/endpoints/courses.py
─────────────────────────────────────────────────────────────────────────────
Module Khóa học — quản lý các khóa đào tạo K01, K47-25...

Luồng nghiệp vụ:
  1. Admin tạo Course (K47-25, start_date, exam_date, pass_score...)
  2. Khi Trainee được tạo → gán course_id
  3. Sau ngày thi → Admin nhập KQ thi hàng loạt (bulk import)
  4. System tự tick KPI "exam" cho trainee đạt điểm
─────────────────────────────────────────────────────────────────────────────
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import datetime, date

from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Course, CourseStatus, Trainee, User,
    TraineeKPIProgress, TraineeCareKPI, TraineeCareKPIStatus,
)

router = APIRouter()

ALLOWED_ROLES = ("admin", "manager", "hr")


# ─────────────────────────────────────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────────────────────────────────────

def _serialize_course(c: Course, db: Session) -> dict:
    trainee_count = db.query(Trainee).filter(Trainee.course_id == c.id).count()
    passed_count  = db.query(Trainee).filter(
        Trainee.course_id   == c.id,
        Trainee.exam_result == "Đạt",
    ).count()

    return {
        "id":           c.id,
        "code":         c.code,
        "name":         c.name,
        "description":  c.description,
        "start_date":   c.start_date,
        "end_date":     c.end_date,
        "exam_date":    c.exam_date,
        "exam_date_retry": c.exam_date_retry,
        "max_trainees": c.max_trainees,
        "pass_score":   c.pass_score,
        "status":       c.status,
        "team_id":      c.team_id,
        "team":         {"id": c.team.id, "name": c.team.name} if c.team else None,
        "created_at":   c.created_at,
        # Stats
        "trainee_count": trainee_count,
        "passed_count":  passed_count,
        "pass_rate":     round(passed_count / trainee_count * 100, 1) if trainee_count else 0,
    }


def _auto_update_exam_kpi(trainee: Trainee, db: Session, updated_by_user_id: int):
    """
    Sau khi cập nhật exam_score/exam_result của trainee,
    tự động tick KPI 'exam' nếu đạt.
    """
    from app.api.v1.endpoints.trainee_care import _check_and_update_ready_to_convert

    kp = db.query(TraineeKPIProgress).filter(
        TraineeKPIProgress.trainee_id == trainee.id,
        TraineeKPIProgress.kpi_key   == TraineeCareKPI.exam,
    ).first()

    if not kp:
        return

    if trainee.exam_result == "Đạt":
        kp.status       = TraineeCareKPIStatus.completed
        kp.value        = f"{trainee.exam_score}/100" if trainee.exam_score else "Đạt"
        kp.completed_at = datetime.utcnow()
    elif trainee.exam_result in ("Không đạt", "Vắng"):
        kp.status = TraineeCareKPIStatus.failed
        kp.value  = f"{trainee.exam_score}/100" if trainee.exam_score else trainee.exam_result

    kp.updated_by_user_id = updated_by_user_id
    kp.updated_at          = datetime.utcnow()
    db.commit()

    _check_and_update_ready_to_convert(trainee.id, db)


# ─────────────────────────────────────────────────────────────────────────────
# CRUD COURSE
# ─────────────────────────────────────────────────────────────────────────────

@router.get("", response_model=dict)
def list_courses(
    page:    int  = Query(1, ge=1),
    size:    int  = Query(20, ge=1, le=100),
    search:  Optional[str]         = None,
    status:  Optional[CourseStatus] = None,
    team_id: Optional[int]         = None,
    db: Session  = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Course).options(joinedload(Course.team))

    if search:
        like = f"%{search}%"
        q = q.filter(Course.name.ilike(like) | Course.code.ilike(like))
    if status:
        q = q.filter(Course.status == status)
    if team_id:
        q = q.filter(Course.team_id == team_id)

    total = q.count()
    items = q.order_by(Course.created_at.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": [_serialize_course(c, db) for c in items],
    }


@router.post("", response_model=dict, status_code=201)
def create_course(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ALLOWED_ROLES:
        raise HTTPException(403, "Không có quyền")

    existing = db.query(Course).filter(Course.code == payload.get("code")).first()
    if existing:
        raise HTTPException(400, f"Mã khóa học '{payload.get('code')}' đã tồn tại")

    course = Course(
        code        = payload["code"],
        name        = payload["name"],
        description = payload.get("description"),
        start_date  = payload.get("start_date"),
        end_date    = payload.get("end_date"),
        exam_date   = payload.get("exam_date"),
        exam_date_retry = payload.get("exam_date_retry"),
        max_trainees = payload.get("max_trainees"),
        pass_score  = payload.get("pass_score", 70.0),
        status      = payload.get("status", CourseStatus.upcoming),
        team_id     = payload.get("team_id"),
        created_by_user_id = current_user.id,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return {"id": course.id, "code": course.code, "message": "Tạo khóa học thành công"}


@router.get("/{course_id}", response_model=dict)
def get_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    course = db.query(Course).options(joinedload(Course.team)).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(404, "Không tìm thấy khóa học")
    return _serialize_course(course, db)


@router.put("/{course_id}", response_model=dict)
def update_course(
    course_id: int,
    payload:   dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ALLOWED_ROLES:
        raise HTTPException(403, "Không có quyền")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(404, "Không tìm thấy khóa học")

    allowed_fields = [
        "name", "description", "start_date", "end_date",
        "exam_date", "exam_date_retry", "max_trainees",
        "pass_score", "status", "team_id",
    ]
    for f in allowed_fields:
        if f in payload:
            setattr(course, f, payload[f])

    db.commit()
    return {"message": "Cập nhật thành công"}


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value != "admin":
        raise HTTPException(403, "Chỉ admin mới có thể xoá khóa học")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(404, "Không tìm thấy khóa học")

    # Kiểm tra có trainee chưa
    trainee_count = db.query(Trainee).filter(Trainee.course_id == course_id).count()
    if trainee_count > 0:
        raise HTTPException(400, f"Không thể xoá — khóa học đang có {trainee_count} học viên")

    db.delete(course)
    db.commit()
    return {"message": "Đã xoá khóa học"}


# ─────────────────────────────────────────────────────────────────────────────
# TRAINEES TRONG COURSE
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{course_id}/trainees", response_model=dict)
def get_course_trainees(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Danh sách học viên trong khóa — kèm KPI progress và KQ thi.
    Dùng để render bảng giống Excel của khách hàng.
    """
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(404, "Không tìm thấy khóa học")

    trainees = db.query(Trainee).options(
        joinedload(Trainee.team),
        joinedload(Trainee.status),
    ).filter(Trainee.course_id == course_id).order_by(Trainee.fullname).all()

    items = []
    for t in trainees:
        # Đếm KPI
        kpi_records = db.query(TraineeKPIProgress).filter(
            TraineeKPIProgress.trainee_id == t.id
        ).all()
        completed_kpi = sum(1 for k in kpi_records if k.status == TraineeCareKPIStatus.completed)

        items.append({
            "id":                t.id,
            "code":              t.code,
            "fullname":          t.fullname,
            "phone":             t.phone,
            "facebook_url":      t.facebook_url,
            "cccd":              t.cccd,
            "region":            t.region,
            "source":            t.source,
            "team":              {"id": t.team.id, "name": t.team.name} if t.team else None,
            "status":            {"id": t.status.id, "name": t.status.name} if t.status else None,
            # Kết quả thi
            "exam_score":        t.exam_score,
            "exam_result":       t.exam_result,
            # KPI progress
            "kpi_completed":     completed_kpi,
            "kpi_total":         6,
            "ready_to_convert":  t.ready_to_convert,
            "converted":         t.converted_to_staff_id is not None,
            # Thông tin hệ thống
            "app_username":      t.app_username,
            "zalo_group_added":  t.zalo_group_added,
            "photo_url":         t.photo_url,
            "start_date":        t.start_date,
        })

    return {
        "course": {
            "id":         course.id,
            "code":       course.code,
            "name":       course.name,
            "exam_date":  course.exam_date,
            "pass_score": course.pass_score,
        },
        "total":  len(items),
        "items":  items,
    }


# ─────────────────────────────────────────────────────────────────────────────
# BULK IMPORT KQ THI — Nhập điểm thi hàng loạt sau ngày thi
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/{course_id}/import-exam-results", response_model=dict)
def bulk_import_exam_results(
    course_id: int,
    payload:   dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Nhập KQ thi hàng loạt cho 1 khóa.

    payload:
    {
        "results": [
            { "trainee_id": 1, "exam_score": 86, "exam_result": "Đạt", "note": "" },
            { "trainee_id": 2, "exam_score": 55, "exam_result": "Không đạt" },
            { "trainee_id": 3, "exam_score": null, "exam_result": "Vắng" }
        ]
    }

    BA note:
    - exam_result chấp nhận: "Đạt" | "Không đạt" | "Vắng"
    - Nếu Đạt → tự động tick KPI 'exam'
    - Nếu Không đạt → KPI 'exam' = failed (chưa chuyển CV được)
    """
    if current_user.role.value not in ALLOWED_ROLES:
        raise HTTPException(403, "Không có quyền")

    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(404, "Không tìm thấy khóa học")

    results      = payload.get("results", [])
    success_list = []
    failed_list  = []

    for item in results:
        trainee_id  = item.get("trainee_id")
        exam_score  = item.get("exam_score")
        exam_result = item.get("exam_result")  # "Đạt" | "Không đạt" | "Vắng"

        trainee = db.query(Trainee).filter(
            Trainee.id        == trainee_id,
            Trainee.course_id == course_id,
        ).first()

        if not trainee:
            failed_list.append({"trainee_id": trainee_id, "reason": "Không tìm thấy trong khóa này"})
            continue

        trainee.exam_score  = exam_score
        trainee.exam_result = exam_result
        if item.get("note"):
            trainee.exam_note = item["note"]

        db.flush()

        # Tự động cập nhật KPI exam
        _auto_update_exam_kpi(trainee, db, current_user.id)

        success_list.append({
            "trainee_id":   trainee_id,
            "fullname":     trainee.fullname,
            "exam_score":   exam_score,
            "exam_result":  exam_result,
            "ready_to_convert": trainee.ready_to_convert,
        })

    db.commit()

    newly_ready = sum(1 for s in success_list if s.get("ready_to_convert"))

    return {
        "message":      f"Đã nhập KQ thi cho {len(success_list)} học viên",
        "success":      len(success_list),
        "failed":       len(failed_list),
        "failed_list":  failed_list,
        "newly_ready":  newly_ready,
        "alert":        f"🎉 {newly_ready} học viên vừa đủ điều kiện chuyển CV!" if newly_ready else None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# BULK ACTIONS TRAINEES — Gán biệt đội, tạo app, thêm Zalo hàng loạt
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/trainees/bulk-update", response_model=dict)
def bulk_update_trainees(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Cập nhật hàng loạt nhiều học viên cùng lúc.

    payload:
    {
        "trainee_ids": [1, 2, 3, 4],
        "updates": {
            "team_id": 2,              // Phân về biệt đội
            "status_id": 3,            // Đổi trạng thái
            "zalo_group_added": true,  // Đã thêm vào nhóm Zalo
            "course_id": 5             // Gán vào khóa học
        }
    }

    BA note:
    - Dùng khi admin chọn nhiều học viên từ bảng → click "Phân về biệt đội"
    - Chỉ cập nhật các field được gửi lên (partial update)
    - "Tạo user" → cần xử lý riêng vì phức tạp hơn (xem endpoint /create-users bên dưới)
    """
    if current_user.role.value not in ALLOWED_ROLES:
        raise HTTPException(403, "Không có quyền")

    trainee_ids = payload.get("trainee_ids", [])
    updates     = payload.get("updates", {})

    if not trainee_ids:
        raise HTTPException(400, "Cần chọn ít nhất 1 học viên")
    if not updates:
        raise HTTPException(400, "Không có thông tin cập nhật")

    ALLOWED_BULK_FIELDS = {
        "team_id", "status_id", "course_id",
        "zalo_group_added", "region",
    }

    trainees = db.query(Trainee).filter(Trainee.id.in_(trainee_ids)).all()
    updated  = 0
    not_found = set(trainee_ids) - {t.id for t in trainees}

    for t in trainees:
        for field, value in updates.items():
            if field in ALLOWED_BULK_FIELDS:
                setattr(t, field, value)
        updated += 1

    db.commit()

    return {
        "message":   f"Đã cập nhật {updated} học viên",
        "updated":   updated,
        "not_found": list(not_found),
    }


@router.post("/trainees/bulk-create-users", response_model=dict)
def bulk_create_app_users(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Tạo tài khoản App cho nhiều học viên cùng lúc.
    Username mặc định = số điện thoại.

    payload: { "trainee_ids": [1, 2, 3] }

    BA note:
    - "Tạo User" trong Excel = kích hoạt tài khoản App nội bộ
    - Sau khi tạo → tự động tick KPI 'app_activated'
    - Thực tế có thể cần gọi API ngoài (App nội bộ) → để TODO hook
    """
    if current_user.role.value not in ALLOWED_ROLES:
        raise HTTPException(403, "Không có quyền")

    from app.api.v1.endpoints.trainee_care import _check_and_update_ready_to_convert

    trainee_ids = payload.get("trainee_ids", [])
    trainees    = db.query(Trainee).filter(Trainee.id.in_(trainee_ids)).all()

    created  = []
    skipped  = []

    for t in trainees:
        if t.app_username:
            skipped.append({"id": t.id, "fullname": t.fullname, "reason": "Đã có tài khoản"})
            continue

        # Username mặc định = SĐT, có thể override sau
        app_username    = t.phone or f"hv_{t.id}"
        t.app_username  = app_username

        # Tick KPI app_activated
        kp = db.query(TraineeKPIProgress).filter(
            TraineeKPIProgress.trainee_id == t.id,
            TraineeKPIProgress.kpi_key   == TraineeCareKPI.app_activated,
        ).first()
        if kp and kp.status != TraineeCareKPIStatus.completed:
            kp.status       = TraineeCareKPIStatus.completed
            kp.value        = app_username
            kp.completed_at = datetime.utcnow()
            kp.updated_by_user_id = current_user.id

        db.flush()
        _check_and_update_ready_to_convert(t.id, db)

        created.append({"id": t.id, "fullname": t.fullname, "app_username": app_username})

    db.commit()

    return {
        "message": f"Đã tạo tài khoản cho {len(created)} học viên",
        "created": created,
        "skipped": skipped,
        # TODO: Hook gọi API App nội bộ ở đây
        "note": "Cần sync với hệ thống App nội bộ để kích hoạt tài khoản thực tế",
    }