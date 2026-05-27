"""
Google Sheets Export — HoáExam
Tự động đẩy kết quả thi vào Google Sheets sau mỗi lần nộp bài.

Setup:
  1. Tạo Service Account tại https://console.cloud.google.com/
  2. Download credentials JSON → lưu vào GOOGLE_SHEETS_CREDENTIALS_JSON trong .env
  3. Share Google Sheet với email service account (Editor)
  4. Điền GOOGLE_SHEETS_ID vào .env
"""
import json
import os
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

# ── Tên các sheet tab ──────────────────────────────────────
SHEET_RESULTS    = 'Kết quả thi'
SHEET_SUMMARY    = 'Tổng hợp lớp'
SHEET_VIOLATIONS = 'Vi phạm'

# Header rows
RESULTS_HEADERS = [
    'STT', 'Họ tên', 'Email', 'Đề thi', 'Điểm', 'Thang điểm',
    'Đạt/Không đạt', 'Số câu đúng', 'Tổng câu', 'Vi phạm tab',
    'Cách nộp', 'Thời gian bắt đầu', 'Thời gian nộp', 'Ngày thi',
]

SUMMARY_HEADERS = [
    'Đề thi', 'Tổng lượt thi', 'Điểm TB', 'Điểm cao nhất',
    'Điểm thấp nhất', 'Tỷ lệ đạt (%)', 'Lần cập nhật',
]

VIOLATIONS_HEADERS = [
    'Họ tên', 'Email', 'Đề thi', 'Số lần vi phạm', 'Ngày thi',
]


def _get_client():
    """Tạo gspread client từ Service Account credentials."""
    import gspread
    from google.oauth2.service_account import Credentials

    creds_path = os.getenv('GOOGLE_SHEETS_CREDENTIALS_JSON', '')
    if not creds_path or not os.path.exists(creds_path):
        raise FileNotFoundError(
            f'Không tìm thấy file credentials: {creds_path}\n'
            'Hãy tạo Service Account và điền đường dẫn vào GOOGLE_SHEETS_CREDENTIALS_JSON'
        )

    scopes = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive',
    ]
    creds = Credentials.from_service_account_file(creds_path, scopes=scopes)
    return gspread.authorize(creds)


def _get_or_create_sheet(spreadsheet, name: str, headers: list) -> any:
    """Lấy worksheet theo tên, tạo mới và thêm header nếu chưa có."""
    try:
        ws = spreadsheet.worksheet(name)
    except Exception:
        ws = spreadsheet.add_worksheet(title=name, rows=1000, cols=len(headers))
        ws.append_row(headers, value_input_option='USER_ENTERED')
        # Format header row
        ws.format('A1:Z1', {
            'backgroundColor': {'red': 0.17, 'green': 0.43, 'blue': 0.29},
            'textFormat': {'bold': True, 'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}},
            'horizontalAlignment': 'CENTER',
        })
    return ws


def export_attempt(attempt) -> bool:
    """
    Đẩy kết quả 1 lần thi lên Google Sheets.
    Gọi sau khi attempt được submit thành công.
    Returns True nếu thành công.
    """
    sheet_id = os.getenv('GOOGLE_SHEETS_ID', '')
    if not sheet_id:
        logger.warning('GOOGLE_SHEETS_ID chưa được cài đặt — bỏ qua export.')
        return False

    try:
        client = _get_client()
        spreadsheet = client.open_by_key(sheet_id)

        exam    = attempt.exam
        student = attempt.student
        score   = attempt.score or 0
        passed  = score >= exam.passing_score

        # Đếm câu đúng
        questions = list(exam.questions.all())
        correct_count = 0
        for q in questions:
            student_ans = str(attempt.answers.get(str(q.id), '')).strip().upper()
            if student_ans == str(q.correct_answer).strip().upper():
                correct_count += 1

        # ── Tab 1: Kết quả thi ──────────────────────────
        ws_results = _get_or_create_sheet(spreadsheet, SHEET_RESULTS, RESULTS_HEADERS)
        existing   = ws_results.get_all_values()
        next_stt   = max(1, len(existing))  # STT tự tăng

        started_vn  = _fmt_dt(attempt.started_at)
        submitted_vn = _fmt_dt(attempt.submitted_at)
        date_vn     = attempt.submitted_at.strftime('%d/%m/%Y') if attempt.submitted_at else ''

        submit_type = 'Tự động (vi phạm)' if attempt.status == 'auto_submitted' else 'Học sinh nộp'

        new_row = [
            next_stt,
            student.get_full_name() or student.username,
            student.email,
            exam.title,
            score,
            10,
            'Đạt' if passed else 'Không đạt',
            correct_count,
            len(questions),
            attempt.tab_violations,
            submit_type,
            started_vn,
            submitted_vn,
            date_vn,
        ]

        # Kiểm tra đã có dòng này chưa (tránh duplicate)
        email_col = 3  # 1-indexed = cột Email
        exam_col  = 4
        all_rows  = ws_results.get_all_values()[1:]  # bỏ header
        already_exists = any(
            r[email_col - 1] == student.email and r[exam_col - 1] == exam.title
            for r in all_rows if len(r) >= exam_col
        )
        if already_exists:
            # Update dòng cũ thay vì append
            for i, r in enumerate(all_rows, start=2):
                if len(r) >= exam_col and r[email_col-1] == student.email and r[exam_col-1] == exam.title:
                    ws_results.update(f'A{i}:N{i}', [new_row])
                    break
        else:
            ws_results.append_row(new_row, value_input_option='USER_ENTERED')

        # Colour kết quả: xanh = đạt, đỏ = không đạt
        last_row = len(ws_results.get_all_values())
        pass_color = {'red': 0.82, 'green': 0.94, 'blue': 0.87} if passed else {'red': 1, 'green': 0.87, 'blue': 0.87}
        ws_results.format(f'G{last_row}', {'backgroundColor': pass_color})

        # ── Tab 2: Tổng hợp lớp ────────────────────────
        _update_summary(spreadsheet, exam)

        # ── Tab 3: Vi phạm (nếu có) ────────────────────
        if attempt.tab_violations > 0:
            ws_viol = _get_or_create_sheet(spreadsheet, SHEET_VIOLATIONS, VIOLATIONS_HEADERS)
            ws_viol.append_row([
                student.get_full_name() or student.username,
                student.email,
                exam.title,
                attempt.tab_violations,
                date_vn,
            ], value_input_option='USER_ENTERED')

        logger.info(f'✅ Exported {student.email} — {exam.title} → Google Sheets')
        return True

    except Exception as e:
        logger.error(f'❌ Google Sheets export failed: {e}')
        return False


def _update_summary(spreadsheet, exam):
    """Tính toán lại thống kê tổng hợp cho một đề thi."""
    from exams.models import ExamAttempt

    ws = _get_or_create_sheet(spreadsheet, SHEET_SUMMARY, SUMMARY_HEADERS)
    attempts = ExamAttempt.objects.filter(
        exam=exam,
        status__in=['submitted', 'auto_submitted'],
        score__isnull=False,
    )
    if not attempts.exists():
        return

    scores     = [a.score for a in attempts]
    passed_cnt = sum(1 for s in scores if s >= exam.passing_score)
    avg        = round(sum(scores) / len(scores), 2)
    hi         = max(scores)
    lo         = min(scores)
    pass_rate  = round(passed_cnt / len(scores) * 100, 1)
    updated_at = datetime.now().strftime('%d/%m/%Y %H:%M')

    # Tìm dòng exam đã có hay chưa
    all_rows = ws.get_all_values()[1:]
    found_row = None
    for i, r in enumerate(all_rows, start=2):
        if r and r[0] == exam.title:
            found_row = i
            break

    summary_row = [exam.title, len(scores), avg, hi, lo, pass_rate, updated_at]
    if found_row:
        ws.update(f'A{found_row}:G{found_row}', [summary_row])
    else:
        ws.append_row(summary_row, value_input_option='USER_ENTERED')


def export_all_attempts(exam) -> int:
    """
    Export toàn bộ kết quả của một đề thi.
    Dùng khi giáo viên muốn sync lại toàn bộ.
    Returns số lượng records đã export.
    """
    from exams.models import ExamAttempt
    attempts = ExamAttempt.objects.filter(
        exam=exam, status__in=['submitted', 'auto_submitted']
    ).select_related('student', 'exam')

    count = 0
    for attempt in attempts:
        if export_attempt(attempt):
            count += 1
    return count


def _fmt_dt(dt) -> str:
    """Format datetime thành chuỗi Việt Nam."""
    if not dt:
        return ''
    try:
        from django.utils import timezone
        local = timezone.localtime(dt)
        return local.strftime('%H:%M:%S %d/%m/%Y')
    except Exception:
        return str(dt)
