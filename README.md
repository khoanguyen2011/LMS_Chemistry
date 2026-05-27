# ⚗️ HoáExam — Hệ thống thi trực tuyến

## Cài đặt nhanh

### 1. Clone & cài thư viện
```bash
pip install -r requirements.txt
```

### 2. Tạo file .env
```bash
cp .env.example .env
# Điền đầy đủ các biến môi trường
```

### 3. Tạo database PostgreSQL
```sql
CREATE DATABASE hoaexam;
```

### 4. Migrate & tạo superuser
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Cấu hình Google OAuth
1. Vào https://console.cloud.google.com/
2. Tạo project mới → APIs & Services → Credentials
3. Tạo OAuth 2.0 Client ID (Web application)
4. Thêm Authorized redirect URIs:
   - `http://localhost:8000/accounts/google/login/callback/`
5. Copy Client ID & Secret vào file `.env`
6. Chạy server: `python manage.py runserver`
7. Vào Admin: http://localhost:8000/admin/
8. Sites → Đổi domain thành `localhost:8000`
9. Social Applications → Thêm Google app với credentials

### 6. Chạy server
```bash
python manage.py runserver
```

## Cấu trúc project
```
hoaexam/
├── config/          # Settings, URLs chính
├── accounts/        # User model, Auth, Google Login
├── exams/           # Đề thi, câu hỏi, bài nộp (module sau)
├── templates/       # HTML templates
├── static/          # CSS, JS, images
└── media/           # File upload (đề thi PDF/Word)
```

## Modules roadmap
- [x] Module 1: Auth + Google Login
- [ ] Module 2: Upload đề thi PDF/Word/HTML
- [ ] Module 3: Giao diện thi (split layout)
- [ ] Module 4: Anti-tab + auto-submit
- [ ] Module 5: Chấm điểm & trả kết quả
- [ ] Module 6: Dashboard giáo viên
- [ ] Module 7: Google Sheets export
- [ ] Module 8: Phân tích & báo cáo
