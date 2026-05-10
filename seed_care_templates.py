import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.session import SessionLocal
from app.models.models import CareQuestionTemplate

SEED_DATA = [
    # focused_100
    {"activity_level": "focused_100", "topic": "đăng_tin", "question": "Đợt này anh/chị chăm nhiều khách không?", "sort_order": 1},
    {"activity_level": "focused_100", "topic": "đăng_tin", "question": "Đăng tin trên các nền tảng nào?", "sort_order": 2},
    {"activity_level": "focused_100", "topic": "đăng_tin", "question": "Mỗi ngày đăng bao nhiêu tin?", "sort_order": 3},
    {"activity_level": "focused_100", "topic": "video",    "question": "Em thấy đợt này anh/chị đang tìm hiểu đăng thêm mảng video ngắn?", "sort_order": 4},
    {"activity_level": "focused_100", "topic": "khách",    "question": "Mỗi tuần dẫn được bao nhiêu khách?", "sort_order": 5},
    {"activity_level": "focused_100", "topic": "bán_hàng", "question": "Đang tập trung bán phân khúc nào?", "sort_order": 6},
    {"activity_level": "focused_100", "topic": "khảo_sát",  "question": "Đối tượng cần khảo sát nhà — Phân khúc bán hàng?", "sort_order": 10},
    {"activity_level": "focused_100", "topic": "quảng_cáo", "question": "Quảng cáo FB — 1 tuần chạy bao nhiêu chiến lược, ngân sách bao nhiêu?", "sort_order": 11},
    # not_focused
    {"activity_level": "not_focused", "topic": "bán_hàng", "question": "Đợt này anh/chị có tập trung bán hàng không?", "sort_order": 1},
    {"activity_level": "not_focused", "topic": "khách",    "question": "Chăm nhiều khách không? Mỗi tuần dẫn được bao nhiêu khách?", "sort_order": 2},
    {"activity_level": "not_focused", "topic": "đăng_tin", "question": "Đăng tin trên nền tảng nào?", "sort_order": 3},
    {"activity_level": "not_focused", "topic": "khảo_sát", "question": "Có đi khảo sát nhà để đăng tin không?", "sort_order": 4},
    # inactive
    {"activity_level": "inactive", "topic": "bán_hàng",   "question": "Đợt này anh/chị có tập trung bán hàng không?", "sort_order": 1},
    {"activity_level": "inactive", "topic": "bán_hàng",   "question": "Anh/chị bận công việc gì hay sao?", "sort_order": 2},
    {"activity_level": "inactive", "topic": "định_hướng", "question": "Hay anh/chị có định hướng khác?", "sort_order": 3},
]

def seed():
    db = SessionLocal()
    try:
        # Kiểm tra đã có data chưa, tránh insert trùng
        existing = db.query(CareQuestionTemplate).count()
        if existing > 0:
            print(f"⚠️  Đã có {existing} câu hỏi trong DB, bỏ qua seed.")
            return
        for d in SEED_DATA:
            db.add(CareQuestionTemplate(**d))
        db.commit()
        print(f"✅ Đã seed {len(SEED_DATA)} câu hỏi thành công!")
    except Exception as e:
        db.rollback()
        print(f"❌ Lỗi: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed()