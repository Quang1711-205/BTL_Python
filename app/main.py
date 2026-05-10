from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.api.v1 import api_router
from app.api.v1.endpoints import auth

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 🏢 Hệ thống Quản lý Nhân sự Môi giới Bất động sản

### Modules:
- 👤 **Auth** – Đăng nhập, JWT, quản lý tài khoản
- 🏘️ **Biệt đội** – CRUD + xem thành viên theo nhóm
- 👔 **Chuyên viên** – Danh sách, trạng thái, lịch sử
- 🎓 **Học viên** – Tiến độ học, chuyển thành chuyên viên
- 🤝 **Ứng viên** – Pipeline tuyển dụng Kanban
- 📅 **Họp / Đào tạo** – Tạo buổi họp, mời, điểm danh
- 🔔 **Nhắc nhở & Liên hệ** – Log tương tác, nhắc nhở
- 📊 **Dashboard** – KPIs, thống kê tham dự, monthly trend
- 📥 **Export Excel** – Xuất tất cả danh sách ra .xlsx (có chart)
    """,
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ─── CORS ───────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routes ─────────────────────────────────────────────────────────────────
app.include_router(api_router, prefix="/api/v1")
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])

@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
        "status": "running",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
