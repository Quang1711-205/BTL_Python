from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from datetime import datetime, date
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import (
    Candidate, CandidateStatusHistory, Trainee, Staff, User,
    CandidatePipelineStatus
)
from app.schemas.personnel import (
    CandidateCreate, CandidateUpdate,
    CandidatePipelineUpdate, CandidateConvert
)

router = APIRouter()


@router.get("", response_model=dict)
def list_candidates(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    team_id: Optional[int] = None,
    pipeline_status: Optional[CandidatePipelineStatus] = None,
    source: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Candidate).options(joinedload(Candidate.team))

    if search:
        like = f"%{search}%"
        q = q.filter(
            Candidate.fullname.ilike(like) |
            Candidate.phone.ilike(like) |
            Candidate.email.ilike(like)
        )
    if team_id:
        q = q.filter(Candidate.team_id == team_id)
    if pipeline_status:
        q = q.filter(Candidate.pipeline_status == pipeline_status)
    if source:
        q = q.filter(Candidate.source.ilike(f"%{source}%"))

    total = q.count()
    items = q.order_by(Candidate.created_at.desc()).offset((page - 1) * size).limit(size).all()

    return {
        "total": total, "page": page, "size": size,
        "pages": (total + size - 1) // size,
        "items": [
            {
                "id": c.id, "fullname": c.fullname,
                "phone": c.phone, "email": c.email,
                "position": c.position, "source": c.source,
                "pipeline_status": c.pipeline_status,
                "interview_at": c.interview_at,
                "team": {"id": c.team.id, "name": c.team.name} if c.team else None,
                "created_at": c.created_at,
            } for c in items
        ],
    }


@router.get("/pipeline", response_model=dict)
def get_pipeline_board(
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Kanban board: group candidates by pipeline_status"""
    q = db.query(Candidate).options(joinedload(Candidate.team))
    if team_id:
        q = q.filter(Candidate.team_id == team_id)

    all_candidates = q.filter(
        Candidate.pipeline_status.notin_([
            CandidatePipelineStatus.accepted,
            CandidatePipelineStatus.rejected,
            CandidatePipelineStatus.dropped,
        ])
    ).all()

    board = {s.value: [] for s in CandidatePipelineStatus}

    for c in all_candidates:
        board[c.pipeline_status.value].append({
            "id": c.id, "fullname": c.fullname,
            "phone": c.phone, "source": c.source,
            "team": {"id": c.team.id, "name": c.team.name} if c.team else None,
            "interview_at": c.interview_at,
            "created_at": c.created_at,
        })

    return board


@router.post("", response_model=dict, status_code=201)
def create_candidate(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    candidate = Candidate(**payload.model_dump())
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return {"id": candidate.id, "fullname": candidate.fullname, "message": "Thêm ứng viên thành công"}


@router.get("/{candidate_id}", response_model=dict)
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    c = db.query(Candidate).options(
        joinedload(Candidate.team),
        joinedload(Candidate.status_histories),
    ).filter(Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")

    return {
        "id": c.id, "fullname": c.fullname,
        "phone": c.phone, "email": c.email,
        "date_of_birth": c.date_of_birth,
        "position": c.position, "source": c.source,
        "cv_url": c.cv_url, "note": c.note,
        "pipeline_status": c.pipeline_status,
        "interview_at": c.interview_at,
        "team": {"id": c.team.id, "name": c.team.name} if c.team else None,
        "converted_to_trainee_id": c.converted_to_trainee_id,
        "converted_to_staff_id": c.converted_to_staff_id,
        "converted_at": c.converted_at,
        "created_at": c.created_at,
        "status_histories": [
            {
                "old": h.old_pipeline_status,
                "new": h.new_pipeline_status,
                "at": h.changed_at,
                "note": h.note,
            } for h in c.status_histories
        ],
    }


@router.put("/{candidate_id}", response_model=dict)
def update_candidate(
    candidate_id: int,
    payload: CandidateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    c = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


@router.patch("/{candidate_id}/pipeline", response_model=dict)
def update_pipeline_status(
    candidate_id: int,
    payload: CandidatePipelineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    c = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")

    history = CandidateStatusHistory(
        candidate_id=candidate_id,
        old_pipeline_status=c.pipeline_status,
        new_pipeline_status=payload.pipeline_status,
        note=payload.note,
        changed_by_user_id=current_user.id,
    )
    db.add(history)

    c.pipeline_status = payload.pipeline_status
    db.commit()
    return {"message": f"Đã chuyển sang '{payload.pipeline_status.value}'"}


@router.post("/{candidate_id}/convert", response_model=dict)
def convert_candidate(
    candidate_id: int,
    payload: CandidateConvert,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    c = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
    if c.converted_at:
        raise HTTPException(status_code=400, detail="Ứng viên đã được chuyển đổi trước đó")

    if payload.convert_to == "trainee":
        count = db.query(Trainee).count()
        code = f"HV{str(count + 1).zfill(4)}"
        new_obj = Trainee(
            code=code, fullname=c.fullname,
            phone=c.phone, email=c.email,
            date_of_birth=c.date_of_birth,
            team_id=payload.team_id or c.team_id,
            status_id=payload.status_id,
            start_date=payload.date_joined or date.today(),
            note=payload.note,
        )
        db.add(new_obj)
        db.flush()
        c.converted_to_trainee_id = new_obj.id
        result_id = new_obj.id
        result_code = code
        label = "học viên"

    elif payload.convert_to == "staff":
        count = db.query(Staff).count()
        code = f"CV{str(count + 1).zfill(4)}"
        new_obj = Staff(
            code=code, fullname=c.fullname,
            phone=c.phone, email=c.email,
            date_of_birth=c.date_of_birth,
            team_id=payload.team_id or c.team_id,
            status_id=payload.status_id,
            date_joined=payload.date_joined or date.today(),
            note=payload.note,
        )
        db.add(new_obj)
        db.flush()
        c.converted_to_staff_id = new_obj.id
        result_id = new_obj.id
        result_code = code
        label = "chuyên viên"
    else:
        raise HTTPException(status_code=400, detail="convert_to phải là 'trainee' hoặc 'staff'")

    c.converted_at = datetime.utcnow()
    c.pipeline_status = CandidatePipelineStatus.accepted

    history = CandidateStatusHistory(
        candidate_id=candidate_id,
        old_pipeline_status=c.pipeline_status,
        new_pipeline_status=CandidatePipelineStatus.accepted,
        note=f"Chuyển thành {label} {result_code}",
        changed_by_user_id=current_user.id,
    )
    db.add(history)
    db.commit()

    return {
        "message": f"Đã chuyển thành {label} thành công",
        "new_id": result_id,
        "new_code": result_code,
    }


@router.delete("/{candidate_id}")
def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    c = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy ứng viên")
    db.delete(c)
    db.commit()
    return {"message": "Đã xoá ứng viên"}
