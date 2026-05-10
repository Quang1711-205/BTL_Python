"""
Seed script: tạo dữ liệu mẫu ban đầu.
Chạy: python seed.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from app.db.session import SessionLocal, engine
from app.db.session import Base
from app.models.models import (
    User, Team, Status, Staff, Trainee, Candidate,
    UserRole, StatusType, CandidatePipelineStatus
)
from app.core.security import get_password_hash
from datetime import date


def seed():
    # Create tables if not exist
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # ─── Users ───
        if not db.query(User).filter(User.username == "admin").first():
            admin = User(
                username="admin",
                email="admin@bds.local",
                hashed_password=get_password_hash("Admin@123"),
                full_name="Quản trị viên",
                role=UserRole.admin,
                is_active=True,
            )
            manager = User(
                username="manager01",
                email="manager@bds.local",
                hashed_password=get_password_hash("Manager@123"),
                full_name="Trưởng phòng Kinh doanh",
                role=UserRole.manager,
                is_active=True,
            )
            hr = User(
                username="hr01",
                email="hr@bds.local",
                hashed_password=get_password_hash("Hr@123456"),
                full_name="Nhân sự tổng hợp",
                role=UserRole.hr,
                is_active=True,
            )
            db.add_all([admin, manager, hr])
            db.flush()
            print("✅ Users created")

            # ─── Teams ───
            teams = [
                Team(name="Biệt đội Alpha", code="ALPHA", region="Hà Nội", leader_user_id=manager.id),
                Team(name="Biệt đội Beta",  code="BETA",  region="TP.HCM"),
                Team(name="Biệt đội Gamma", code="GAMMA", region="Đà Nẵng"),
            ]
            db.add_all(teams)
            db.flush()
            print("✅ Teams created")

            # ─── Statuses ───
            staff_statuses = [
                Status(code="active",    name="Đang làm việc",  type=StatusType.staff,  color="#16A34A", sort_order=1),
                Status(code="probation", name="Thử việc",       type=StatusType.staff,  color="#D97706", sort_order=2),
                Status(code="leave",     name="Tạm nghỉ",       type=StatusType.staff,  color="#6B7280", sort_order=3),
                Status(code="resigned",  name="Đã nghỉ việc",   type=StatusType.staff,  color="#DC2626", sort_order=4),
                Status(code="warning",   name="Cảnh cáo",       type=StatusType.staff,  color="#B45309", sort_order=5),
            ]
            trainee_statuses = [
                Status(code="training",    name="Đang đào tạo",  type=StatusType.trainee, color="#2563EB", sort_order=1),
                Status(code="t_completed", name="Hoàn thành KH", type=StatusType.trainee, color="#16A34A", sort_order=2),
                Status(code="t_dropped",   name="Nghỉ học",      type=StatusType.trainee, color="#DC2626", sort_order=3),
            ]
            candidate_statuses = [
                Status(code="c_new",       name="Mới nộp",         type=StatusType.candidate, color="#6366F1", sort_order=1),
                Status(code="c_reviewing", name="Đang xem xét",    type=StatusType.candidate, color="#D97706", sort_order=2),
                Status(code="c_accepted",  name="Đã nhận",         type=StatusType.candidate, color="#16A34A", sort_order=3),
                Status(code="c_rejected",  name="Đã từ chối",      type=StatusType.candidate, color="#DC2626", sort_order=4),
            ]
            all_statuses = staff_statuses + trainee_statuses + candidate_statuses
            db.add_all(all_statuses)
            db.flush()
            print("✅ Statuses created")

            # ─── Sample Staffs ───
            sample_staffs = [
                Staff(code="CV0001", fullname="Nguyễn Văn An", phone="0901234567",
                      email="an.nv@bds.local", team_id=teams[0].id,
                      status_id=staff_statuses[0].id, date_joined=date(2023, 1, 15)),
                Staff(code="CV0002", fullname="Trần Thị Bình", phone="0902345678",
                      email="binh.tt@bds.local", team_id=teams[0].id,
                      status_id=staff_statuses[1].id, date_joined=date(2024, 3, 1)),
                Staff(code="CV0003", fullname="Lê Văn Cường", phone="0903456789",
                      email="cuong.lv@bds.local", team_id=teams[1].id,
                      status_id=staff_statuses[0].id, date_joined=date(2022, 6, 10)),
            ]
            db.add_all(sample_staffs)

            # ─── Sample Trainees ───
            sample_trainees = [
                Trainee(code="HV0001", fullname="Phạm Thị Dung", phone="0911111111",
                        team_id=teams[0].id, status_id=trainee_statuses[0].id,
                        start_date=date(2024, 10, 1), training_program="Khóa môi giới cơ bản K5"),
                Trainee(code="HV0002", fullname="Hoàng Văn Ẹm", phone="0922222222",
                        team_id=teams[1].id, status_id=trainee_statuses[0].id,
                        start_date=date(2024, 11, 15), training_program="Khóa môi giới cơ bản K5"),
            ]
            db.add_all(sample_trainees)

            # ─── Sample Candidates ───
            sample_candidates = [
                Candidate(fullname="Vũ Thị Giang", phone="0933333333",
                          source="Facebook", team_id=teams[0].id,
                          pipeline_status=CandidatePipelineStatus.reviewing),
                Candidate(fullname="Đinh Văn Hùng", phone="0944444444",
                          source="Website", team_id=teams[1].id,
                          pipeline_status=CandidatePipelineStatus.interview_scheduled),
                Candidate(fullname="Bùi Thị Inh", phone="0955555555",
                          source="Giới thiệu", team_id=teams[2].id,
                          pipeline_status=CandidatePipelineStatus.new),
            ]
            db.add_all(sample_candidates)

            db.commit()
            print("✅ Sample staffs, trainees, candidates created")
            print("\n🎉 Seed hoàn tất!")
            print("─" * 40)
            print("Tài khoản đăng nhập:")
            print("  admin / Admin@123    (role: admin)")
            print("  manager01 / Manager@123  (role: manager)")
            print("  hr01 / Hr@123456    (role: hr)")
        else:
            print("ℹ️  Dữ liệu đã tồn tại, bỏ qua seed.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
