from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.db.session import get_db
from app.core.deps import get_current_active_user
from app.models.models import Team, Staff, Trainee, Candidate, User
from app.schemas.team import TeamCreate, TeamUpdate, TeamResponse, TeamSummary

router = APIRouter()


def _enrich(team: Team, db: Session) -> dict:
    return {
        "id": team.id,
        "name": team.name,
        "code": team.code,
        "description": team.description,
        "leader_user_id": team.leader_user_id,
        "region": team.region,
        "is_active": team.is_active,
        "created_at": team.created_at,
        # FIX: team.leader đã được joinedload trước khi gọi hàm này
        "leader": {
            "id": team.leader.id,
            "full_name": team.leader.full_name,
            "username": team.leader.username,
        } if team.leader else None,
        "staff_count": db.query(Staff).filter(Staff.team_id == team.id).count(),
        "trainee_count": db.query(Trainee).filter(Trainee.team_id == team.id).count(),
        "candidate_count": db.query(Candidate).filter(Candidate.team_id == team.id).count(),
    }


@router.get("", response_model=List[dict])
def list_teams(
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Team).options(joinedload(Team.leader))  # FIX: eager load leader
    if is_active is not None:
        q = q.filter(Team.is_active == is_active)
    teams = q.order_by(Team.name).all()
    return [_enrich(t, db) for t in teams]


@router.post("", response_model=dict, status_code=201)
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    if payload.code:
        existing = db.query(Team).filter(Team.code == payload.code).first()
        if existing:
            raise HTTPException(status_code=400, detail="Mã biệt đội đã tồn tại")

    # FIX: validate leader_user_id nếu có
    if payload.leader_user_id:
        leader = db.query(User).filter(User.id == payload.leader_user_id).first()
        if not leader:
            raise HTTPException(status_code=400, detail="Trưởng đội không tồn tại")

    team = Team(**payload.model_dump())
    db.add(team)
    db.commit()
    # FIX: refresh với joinedload leader
    db.refresh(team)
    team = db.query(Team).options(joinedload(Team.leader)).filter(Team.id == team.id).first()
    return _enrich(team, db)


@router.get("/{team_id}", response_model=dict)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    team = db.query(Team).options(joinedload(Team.leader)).filter(Team.id == team_id).first()  # FIX
    if not team:
        raise HTTPException(status_code=404, detail="Không tìm thấy biệt đội")
    return _enrich(team, db)


@router.put("/{team_id}", response_model=dict)
def update_team(
    team_id: int,
    payload: TeamUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value not in ("admin", "manager", "hr"):
        raise HTTPException(status_code=403, detail="Không có quyền")

    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Không tìm thấy biệt đội")

    # FIX: validate leader_user_id nếu có
    if payload.leader_user_id:
        leader = db.query(User).filter(User.id == payload.leader_user_id).first()
        if not leader:
            raise HTTPException(status_code=400, detail="Trưởng đội không tồn tại")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(team, field, value)
    db.commit()

    # FIX: reload với joinedload
    team = db.query(Team).options(joinedload(Team.leader)).filter(Team.id == team_id).first()
    return _enrich(team, db)


@router.delete("/{team_id}")
def delete_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Chỉ admin mới có thể xoá biệt đội")

    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Không tìm thấy biệt đội")

    team.is_active = False
    db.commit()
    return {"message": "Đã vô hiệu hoá biệt đội"}


@router.get("/{team_id}/members", response_model=dict)
def get_team_members(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Không tìm thấy biệt đội")

    # FIX: joinedload status để tránh lazy load lỗi sau khi session flush
    staffs = db.query(Staff).options(
        joinedload(Staff.status)
    ).filter(Staff.team_id == team_id).all()

    trainees = db.query(Trainee).options(
        joinedload(Trainee.status)
    ).filter(Trainee.team_id == team_id).all()

    candidates = db.query(Candidate).filter(Candidate.team_id == team_id).all()

    def staff_summary(s):
        return {
            "id": s.id, "code": s.code, "fullname": s.fullname,
            "phone": s.phone, "email": s.email,
            "date_joined": s.date_joined,
            "status": {
                "id": s.status.id,
                "name": s.status.name,
                "color": s.status.color,
            } if s.status else None,
        }

    def trainee_summary(t):
        return {
            "id": t.id, "code": t.code, "fullname": t.fullname,
            "phone": t.phone, "training_program": t.training_program,
            "start_date": t.start_date,
            "status": {
                "id": t.status.id,
                "name": t.status.name,
                "color": t.status.color,  # FIX: thêm color cho trainee
            } if t.status else None,
        }

    def candidate_summary(c):
        return {
            "id": c.id, "fullname": c.fullname,
            "phone": c.phone,
            "source": c.source,
            "pipeline_status": c.pipeline_status,  # enum value
        }

    return {
        "team": {"id": team.id, "name": team.name},
        "staffs": [staff_summary(s) for s in staffs],
        "trainees": [trainee_summary(t) for t in trainees],
        "candidates": [candidate_summary(c) for c in candidates],
    }


# Endpoint mới: lấy danh sách users để chọn trưởng đội
@router.get("-leaders/users", response_model=List[dict])
def list_potential_leaders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Trả về users có role phù hợp làm trưởng đội"""
    users = db.query(User).filter(
        User.is_active == True,
        User.role.in_(["admin", "manager", "team_leader"])
    ).order_by(User.full_name).all()
    return [{"id": u.id, "full_name": u.full_name, "username": u.username, "role": u.role} for u in users]