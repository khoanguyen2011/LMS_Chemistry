# 🚀 Hướng dẫn Deploy HoáExam lên Railway

Thời gian ước tính: **15–20 phút**

---

## Bước 1 — Chuẩn bị repository Git

```bash
# Trong thư mục hoaexam/
git init
git add .
git commit -m "Initial commit — HoáExam full stack"
```

Đẩy lên GitHub (tạo repo mới tại github.com):
```bash
git remote add origin https://github.com/YOUR_USERNAME/hoaexam.git
git branch -M main
git push -u origin main
```

---

## Bước 2 — Tạo project trên Railway

1. Vào **https://railway.app** → Đăng ký / Đăng nhập bằng GitHub
2. Click **New Project → Deploy from GitHub repo**
3. Chọn repo `hoaexam` vừa tạo → **Deploy Now**

Railway sẽ tự nhận `railway.json` và bắt đầu build.

---

## Bước 3 — Thêm PostgreSQL

Trong Railway project:

1. Click **+ New** → **Database → Add PostgreSQL**
2. Railway tự tạo database và inject biến `DATABASE_URL` vào service

---

## Bước 4 — Cấu hình Environment Variables

Vào **Service → Variables → Raw Editor**, dán vào:

```env
DJANGO_SETTINGS_MODULE=config.settings_production
SECRET_KEY=<tạo chuỗi random 50 ký tự>
DEBUG=False
ALLOWED_HOSTS=<your-app>.up.railway.app

# Google OAuth (copy từ Google Cloud Console)
GOOGLE_CLIENT_ID=xxxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxx

# Google Sheets (nếu đã cài)
GOOGLE_SHEETS_ID=your-sheet-id
# Note: credentials JSON phải upload riêng (xem bên dưới)
```

**Tạo SECRET_KEY nhanh:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

---

## Bước 5 — Upload Google Sheets Credentials (nếu dùng)

Railway không hỗ trợ upload file trực tiếp. Có 2 cách:

### Cách A — Encode base64 vào env var (khuyên dùng)
```bash
# Trên máy local:
base64 -i service-account-credentials.json | tr -d '\n'
# Copy output → thêm vào Railway env:
# GOOGLE_SHEETS_CREDENTIALS_B64=<base64 string>
```

Thêm vào `settings_production.py`:
```python
import base64, json, tempfile
b64 = os.getenv('GOOGLE_SHEETS_CREDENTIALS_B64', '')
if b64:
    creds_data = base64.b64decode(b64).decode()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w')
    tmp.write(creds_data)
    tmp.close()
    os.environ['GOOGLE_SHEETS_CREDENTIALS_JSON'] = tmp.name
```

### Cách B — Railway Volume (paid plan)
Dùng Railway Volume để mount file persistent.

---

## Bước 6 — Cấu hình Google OAuth Redirect URI

Sau khi có URL Railway (ví dụ `https://hoaexam-production.up.railway.app`):

1. Vào **Google Cloud Console → APIs & Services → Credentials**
2. Click vào OAuth Client ID đã tạo
3. Thêm vào **Authorized redirect URIs**:
   ```
   https://hoaexam-production.up.railway.app/accounts/google/login/callback/
   ```
4. Save

---

## Bước 7 — Cài đặt trong Django Admin

Sau khi deploy thành công:

1. Tạo superuser:
   ```bash
   # Railway → Service → Shell (hoặc dùng Railway CLI)
   python manage.py createsuperuser --settings=config.settings_production
   ```
   
   Hoặc dùng Railway CLI:
   ```bash
   railway run python manage.py createsuperuser
   ```

2. Vào `https://your-app.up.railway.app/admin/`
3. **Sites** → Đổi domain thành domain Railway của bạn
4. **Social Applications → Add**:
   - Provider: Google
   - Name: Google
   - Client ID: (từ env)
   - Secret key: (từ env)
   - Sites: chọn site vừa sửa

---

## Bước 8 — Cấp quyền giáo viên

Trong Admin → **Users** → click vào tài khoản → đổi `role` từ `student` → `teacher`.

---

## Kiểm tra deploy thành công

| URL | Kỳ vọng |
|-----|---------|
| `/health/` | `{"status": "ok"}` |
| `/accounts/login/` | Trang login với nút Google |
| `/admin/` | Django admin |
| `/dashboard/` | Dashboard sau khi login |

---

## Deploy lên Render.com (thay thế Railway)

Render cũng miễn phí và tương tự:

1. **New Web Service** → Connect GitHub repo
2. **Build Command**: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --settings=config.settings_production`
3. **Start Command**: `DJANGO_SETTINGS_MODULE=config.settings_production gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
4. **Environment Variables**: giống Railway ở trên
5. **New PostgreSQL** → copy `DATABASE_URL` vào service

---

## Troubleshooting phổ biến

| Lỗi | Nguyên nhân | Giải pháp |
|-----|-------------|-----------|
| `ALLOWED_HOSTS` error | Thiếu domain | Thêm Railway domain vào env |
| `DisallowedHost` | Sai ALLOWED_HOSTS | Thêm đúng subdomain vào var |
| Static files 404 | Chưa collectstatic | Railway build sẽ tự chạy |
| Google Login lỗi | Sai redirect URI | Thêm URI Railway vào Cloud Console |
| DB connection error | Sai DATABASE_URL | Railway tự inject, kiểm tra service link |
| `500` sau migrate | Migration chưa chạy | `railway run python manage.py migrate` |

---

## Chi phí ước tính Railway

| Plan | Giá | Phù hợp |
|------|-----|---------|
| **Hobby** (free) | $0/tháng | Dev, test, lớp nhỏ < 50 HS |
| **Pro** | $20/tháng | Production, lớp 100–500 HS |
| PostgreSQL | ~$5/tháng | Included trong Pro |

Với 100–500 học sinh và traffic thi không đồng thời, **Hobby plan là đủ dùng**.
