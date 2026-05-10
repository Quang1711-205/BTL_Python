# 🏢 BDS Nhân Sự – Backend API

Hệ thống quản lý nhân sự môi giới bất động sản.  
**Stack:** FastAPI · MySQL 8.0 · SQLAlchemy 2.0 · JWT · openpyxl + xlsxwriter

---

## 📁 Cấu trúc dự án

```
bds_backend/
├── app/
│   ├── api/v1/endpoints/
│   │   ├── auth.py           # Đăng nhập, JWT, quản lý user
│   │   ├── teams.py          # CRUD biệt đội
│   │   ├── staffs.py         # Chuyên viên + trạng thái
│   │   ├── trainees.py       # Học viên + tiến độ đào tạo
│   │   ├── candidates.py     # Ứng viên + pipeline Kanban
│   │   ├── meetings.py       # Buổi họp + mời + điểm danh
│   │   ├── activities.py     # Nhắc nhở + log liên hệ
│   │   ├── statuses.py       # Quản lý trạng thái
│   │   ├── dashboard.py      # Thống kê, KPIs
│   │   └── exports.py        # Export Excel
│   ├── core/
│   │   ├── config.py         # Settings (env vars)
│   │   ├── security.py       # JWT, bcrypt
│   │   └── deps.py           # Auth dependencies
│   ├── db/session.py         # SQLAlchemy engine + session
│   ├── models/models.py      # Tất cả ORM models
│   ├── schemas/              # Pydantic schemas
│   ├── services/
│   │   └── export_service.py # Excel export logic
│   └── main.py               # FastAPI app entry point
├── alembic/                  # Database migrations
├── seed.py                   # Dữ liệu mẫu
├── requirements.txt
├── alembic.ini
└── .env.example
```

---

## 🚀 Cài đặt & Chạy

### 1. Tạo môi trường ảo

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 2. Cài thư viện

```bash
pip install -r requirements.txt
```

### 3. Cấu hình môi trường

```bash
cp .env.example .env
# Chỉnh sửa .env: DATABASE_URL, SECRET_KEY
```

Ví dụ `.env`:
```env
DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/bds_nhansu
SECRET_KEY=your-super-secret-key-at-least-32-characters-long
```

### 4. Tạo database

```sql
CREATE DATABASE bds_nhansu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. Chạy migrations

```bash
alembic upgrade head
```

### 6. Seed dữ liệu mẫu

```bash
python seed.py
```

Tài khoản mặc định:
| Username | Password | Role |
|---|---|---|
| `admin` | `Admin@123` | admin |
| `manager01` | `Manager@123` | manager |
| `hr01` | `Hr@123456` | hr |

### 7. Chạy server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 📖 API Documentation

Sau khi chạy server:
- **Swagger UI:** http://localhost:8000/api/docs
- **ReDoc:** http://localhost:8000/api/redoc

---

## 🔐 Authentication

Tất cả endpoints (trừ `/auth/login`) yêu cầu Bearer token trong header:
```
Authorization: Bearer <access_token>
```

**Flow:**
1. `POST /api/v1/auth/login` → nhận `access_token` + `refresh_token`
2. Dùng `access_token` để gọi API (hết hạn sau 60 phút)
3. `POST /api/v1/auth/refresh` → làm mới token

---

## 📋 API Endpoints tổng quan

### Auth
| Method | Endpoint | Mô tả |
|---|---|---|
| POST | `/api/v1/auth/login` | Đăng nhập |
| POST | `/api/v1/auth/refresh` | Refresh token |
| GET | `/api/v1/auth/me` | Thông tin cá nhân |
| PUT | `/api/v1/auth/me` | Cập nhật thông tin |
| POST | `/api/v1/auth/me/change-password` | Đổi mật khẩu |
| POST | `/api/v1/auth/users` | Tạo tài khoản (admin/manager) |

### Biệt đội
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/teams` | Danh sách biệt đội |
| POST | `/api/v1/teams` | Tạo biệt đội |
| GET | `/api/v1/teams/{id}` | Chi tiết biệt đội |
| PUT | `/api/v1/teams/{id}` | Cập nhật |
| DELETE | `/api/v1/teams/{id}` | Xoá (soft) |
| GET | `/api/v1/teams/{id}/members` | Thành viên biệt đội |

### Chuyên viên
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/staffs?page&size&search&team_id&status_id` | Danh sách + phân trang |
| POST | `/api/v1/staffs` | Thêm chuyên viên |
| GET | `/api/v1/staffs/{id}` | Chi tiết |
| PUT | `/api/v1/staffs/{id}` | Cập nhật |
| DELETE | `/api/v1/staffs/{id}` | Xoá |
| PATCH | `/api/v1/staffs/{id}/status` | Cập nhật trạng thái |
| GET | `/api/v1/staffs/{id}/status-history` | Lịch sử trạng thái |

### Học viên
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/trainees` | Danh sách |
| POST | `/api/v1/trainees` | Thêm học viên |
| GET | `/api/v1/trainees/{id}` | Chi tiết + tiến độ |
| PUT | `/api/v1/trainees/{id}` | Cập nhật |
| POST | `/api/v1/trainees/{id}/convert-to-staff` | Chuyển thành chuyên viên |
| POST | `/api/v1/trainees/{id}/training-items` | Thêm mục học |
| PATCH | `/api/v1/trainees/{id}/training-items/{item_id}` | Cập nhật mục học |
| PATCH | `/api/v1/trainees/{id}/training-items/{item_id}/complete` | Đánh dấu hoàn thành |

### Ứng viên (Pipeline Kanban)
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/candidates` | Danh sách + filter |
| GET | `/api/v1/candidates/pipeline` | Board Kanban theo pipeline |
| POST | `/api/v1/candidates` | Thêm ứng viên |
| GET | `/api/v1/candidates/{id}` | Chi tiết + lịch sử |
| PUT | `/api/v1/candidates/{id}` | Cập nhật |
| PATCH | `/api/v1/candidates/{id}/pipeline` | Chuyển trạng thái pipeline |
| POST | `/api/v1/candidates/{id}/convert` | Chuyển thành HV/CV |
| DELETE | `/api/v1/candidates/{id}` | Xoá |

### Họp / Đào tạo
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/meetings` | Danh sách + filter |
| POST | `/api/v1/meetings` | Tạo buổi họp |
| GET | `/api/v1/meetings/{id}` | Chi tiết + danh sách mời + stats |
| PUT | `/api/v1/meetings/{id}` | Cập nhật |
| DELETE | `/api/v1/meetings/{id}` | Xoá |
| POST | `/api/v1/meetings/{id}/invite` | Mời nhiều người |
| POST | `/api/v1/meetings/{id}/invite-by-team` | Mời cả biệt đội |
| PATCH | `/api/v1/meetings/{id}/attendance` | Cập nhật điểm danh (bulk) |
| DELETE | `/api/v1/meetings/{id}/invitations/{inv_id}` | Xoá lời mời |

### Nhắc nhở & Liên hệ
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/activities/reminders` | Danh sách nhắc nhở |
| POST | `/api/v1/activities/reminders` | Tạo nhắc nhở |
| PUT | `/api/v1/activities/reminders/{id}` | Cập nhật |
| POST | `/api/v1/activities/reminders/{id}/send` | Đánh dấu đã gửi |
| DELETE | `/api/v1/activities/reminders/{id}` | Xoá |
| GET | `/api/v1/activities/contact-logs` | Lịch sử liên hệ |
| POST | `/api/v1/activities/contact-logs` | Thêm log liên hệ |
| DELETE | `/api/v1/activities/contact-logs/{id}` | Xoá log |

### Dashboard / Thống kê
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/dashboard/overview` | KPIs tổng quan |
| GET | `/api/v1/dashboard/meeting-stats` | Thống kê buổi họp |
| GET | `/api/v1/dashboard/staff-attendance` | Tỷ lệ tham dự từng người |
| GET | `/api/v1/dashboard/monthly-summary` | Tổng hợp theo tháng |

### Export Excel
| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/v1/export/staffs` | Xuất danh sách chuyên viên |
| GET | `/api/v1/export/trainees` | Xuất danh sách học viên |
| GET | `/api/v1/export/candidates` | Xuất danh sách ứng viên |
| GET | `/api/v1/export/meeting-attendance` | Xuất thống kê họp (có chart) |
| GET | `/api/v1/export/teams` | Xuất tổng hợp biệt đội |

---

## 🗄️ Database Migration

```bash
# Tạo migration mới sau khi thay đổi models
alembic revision --autogenerate -m "mô tả thay đổi"

# Chạy migration
alembic upgrade head

# Rollback 1 bước
alembic downgrade -1
```

---

## 🧪 Test nhanh với curl

```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Get teams
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/teams

# 3. Get dashboard
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/dashboard/overview

# 4. Export staffs Excel
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/export/staffs \
  --output chuyen_vien.xlsx
```

---

## 🔧 Phân quyền (Roles)

| Role | Quyền |
|---|---|
| `admin` | Toàn quyền |
| `manager` | Tạo/sửa CV, HV, UV, biệt đội, họp |
| `hr` | Tạo/sửa nhân sự, xem tất cả |
| `team_leader` | Sửa nhân sự trong team, cập nhật trạng thái |
| `staff` | Xem danh sách, thêm log liên hệ |

---

## 🗃️ Bảng dữ liệu (MySQL)

```
users · teams · statuses
staffs · staff_status_histories
trainees · training_items
candidates · candidate_status_histories
meetings · meeting_invitations
reminders · contact_logs
```
