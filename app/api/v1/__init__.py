from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, teams, staffs, trainees, candidates,
    meetings, activities, statuses, dashboard, exports, staff_care, care_templates, trainee_care, courses
)

api_router = APIRouter()

api_router.include_router(auth.router,        prefix="/auth",       tags=["Auth"])
api_router.include_router(teams.router,       prefix="/teams",      tags=["Biệt đội"])
api_router.include_router(staffs.router,      prefix="/staffs",     tags=["Chuyên viên"])
api_router.include_router(trainees.router,    prefix="/trainees",   tags=["Học viên"])
api_router.include_router(candidates.router,  prefix="/candidates", tags=["Ứng viên"])
api_router.include_router(meetings.router,    prefix="/meetings",   tags=["Họp / Đào tạo"])
api_router.include_router(activities.router,  prefix="/activities", tags=["Nhắc nhở & Liên hệ"])
api_router.include_router(statuses.router,    prefix="/statuses",   tags=["Trạng thái"])
api_router.include_router(dashboard.router,   prefix="/dashboard",  tags=["Dashboard / Thống kê"])
api_router.include_router(exports.router,     prefix="/export",     tags=["Export Excel"])
api_router.include_router(care_templates.router,   prefix="/care-question-templates", tags=["care-templates"])
api_router.include_router(staff_care.router, prefix="/staffs", tags=["staff-care"] )
api_router.include_router(trainee_care.router, prefix="/trainees", tags=["Học viên - Chăm & KPI"])
api_router.include_router(courses.router, prefix="/courses", tags=["Khóa học"])