# ⚙️ Thiết lập Google Sheets Export

## Bước 1 — Tạo Google Cloud Project

1. Vào https://console.cloud.google.com/
2. Tạo project mới (hoặc dùng project Google OAuth đã có)
3. Vào **APIs & Services → Enable APIs**
4. Tìm và bật **Google Sheets API** + **Google Drive API**

## Bước 2 — Tạo Service Account

1. Vào **APIs & Services → Credentials**
2. Click **Create Credentials → Service Account**
3. Đặt tên: `hoaexam-sheets` → Create
4. Role: **Editor** → Continue → Done
5. Click vào service account vừa tạo → tab **Keys**
6. **Add Key → Create new key → JSON** → Download file

## Bước 3 — Tạo Google Sheet

1. Vào https://sheets.google.com → Tạo spreadsheet mới
2. Đặt tên: `HoáExam - Kết quả thi`
3. Copy **Sheet ID** từ URL:
   ```
   https://docs.google.com/spreadsheets/d/[SHEET_ID_Ở_ĐÂY]/edit
   ```
4. Click **Share** → paste email của service account (trong file JSON, field `client_email`)
5. Cấp quyền **Editor** → Send

## Bước 4 — Điền vào .env

```env
GOOGLE_SHEETS_CREDENTIALS_JSON=/đường/dẫn/đến/credentials.json
GOOGLE_SHEETS_ID=1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms
```

## Kết quả — 3 sheet tab tự động tạo

| Tab | Nội dung |
|-----|---------|
| **Kết quả thi** | Từng dòng = 1 lần nộp bài: họ tên, điểm, đạt/không, vi phạm tab... |
| **Tổng hợp lớp** | Thống kê theo đề thi: điểm TB, tỷ lệ đạt, cao/thấp nhất |
| **Vi phạm** | Danh sách học sinh vi phạm chuyển tab |

## Cách hoạt động

- **Tự động**: mỗi khi học sinh nộp bài → export chạy trong background thread (không làm chậm trang)
- **Thủ công**: giáo viên vào trang đề thi → nhấn nút "Sync kết quả lên Sheets"
- **Idempotent**: nếu học sinh đã có kết quả thì **update dòng cũ**, không duplicate

## Troubleshooting

| Lỗi | Nguyên nhân | Giải pháp |
|-----|-------------|-----------|
| `FileNotFoundError` | Sai đường dẫn file JSON | Kiểm tra GOOGLE_SHEETS_CREDENTIALS_JSON |
| `SpreadsheetNotFound` | Sai Sheet ID | Copy lại ID từ URL |
| `APIError 403` | Chưa share Sheet với service account | Share → email trong `client_email` |
| `APIError 429` | Quá nhiều request | Bình thường, tự retry sau vài giây |
