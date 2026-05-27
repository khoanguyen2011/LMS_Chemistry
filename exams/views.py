import json
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.contrib import messages

from .models import Exam, Question
from .forms import ExamUploadForm, QuestionForm
from .utils import parse_exam_file, detect_file_type


def teacher_required(view_func):
    """Decorator: chỉ giáo viên mới được truy cập."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_teacher:
            return HttpResponseForbidden('Chỉ giáo viên mới có quyền truy cập.')
        return view_func(request, *args, **kwargs)
    return wrapper


# ── Danh sách đề thi (giáo viên) ─────────────────────────
@login_required
@teacher_required
def exam_list(request):
    exams = Exam.objects.filter(created_by=request.user)
    return render(request, 'exams/exam_list.html', {'exams': exams})


# ── Upload & tạo đề thi mới ───────────────────────────────
@login_required
@teacher_required
def exam_create(request):
    if request.method == 'POST':
        form = ExamUploadForm(request.POST, request.FILES)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.created_by = request.user

            # Xác định loại file
            uploaded_file = request.FILES['exam_file']
            exam.file_type = detect_file_type(uploaded_file.name)
            exam.save()

            # Parse file → HTML và cache vào DB
            file_path = exam.exam_file.path
            html = parse_exam_file(file_path, exam.file_type)
            exam.html_content = html
            exam.save(update_fields=['html_content'])

            messages.success(request, f'Đã tạo đề thi "{exam.title}" thành công!')
            return redirect('exam_detail', pk=exam.pk)
    else:
        form = ExamUploadForm()

    return render(request, 'exams/exam_create.html', {'form': form})


# ── Chi tiết đề thi + quản lý câu hỏi ───────────────────
@login_required
@teacher_required
def exam_detail(request, pk):
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    questions = exam.questions.all().order_by('order')
    return render(request, 'exams/exam_detail.html', {
        'exam': exam,
        'questions': questions,
    })


# ── Sửa thông tin đề thi ─────────────────────────────────
@login_required
@teacher_required
def exam_edit(request, pk):
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    if request.method == 'POST':
        form = ExamUploadForm(request.POST, request.FILES, instance=exam)
        if form.is_valid():
            exam = form.save(commit=False)
            if 'exam_file' in request.FILES:
                uploaded_file = request.FILES['exam_file']
                exam.file_type = detect_file_type(uploaded_file.name)
                exam.save()
                html = parse_exam_file(exam.exam_file.path, exam.file_type)
                exam.html_content = html
                exam.save(update_fields=['html_content'])
            else:
                exam.save()
            messages.success(request, 'Đã cập nhật đề thi.')
            return redirect('exam_detail', pk=exam.pk)
    else:
        form = ExamUploadForm(instance=exam)
    return render(request, 'exams/exam_create.html', {'form': form, 'exam': exam})


# ── Đổi trạng thái đề thi ─────────────────────────────────
@login_required
@teacher_required
@require_POST
def exam_publish(request, pk):
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    action = request.POST.get('action')
    if action == 'publish':
        exam.status = Exam.STATUS_PUBLISHED
        messages.success(request, 'Đề thi đã được mở.')
    elif action == 'close':
        exam.status = Exam.STATUS_CLOSED
        messages.success(request, 'Đề thi đã đóng.')
    elif action == 'draft':
        exam.status = Exam.STATUS_DRAFT
        messages.info(request, 'Đề thi chuyển về nháp.')
    exam.save(update_fields=['status'])
    return redirect('exam_detail', pk=exam.pk)


# ── Xoá đề thi ───────────────────────────────────────────
@login_required
@teacher_required
@require_POST
def exam_delete(request, pk):
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    title = exam.title
    # Xoá file vật lý
    if exam.exam_file and os.path.exists(exam.exam_file.path):
        os.remove(exam.exam_file.path)
    exam.delete()
    messages.success(request, f'Đã xoá đề thi "{title}".')
    return redirect('exam_list')


# ── CRUD Câu hỏi (AJAX) ──────────────────────────────────
@login_required
@teacher_required
def question_add(request, exam_pk):
    exam = get_object_or_404(Exam, pk=exam_pk, created_by=request.user)
    if request.method == 'POST':
        data = json.loads(request.body)
        q = Question.objects.create(
            exam=exam,
            question_type=data.get('question_type', 'mc'),
            text=data.get('text', ''),
            options=data.get('options', []),
            correct_answer=data.get('correct_answer', ''),
            points=float(data.get('points', 1.0)),
            order=exam.questions.count() + 1,
        )
        return JsonResponse({'id': str(q.id), 'order': q.order, 'text': q.text})
    return JsonResponse({'error': 'POST only'}, status=405)


@login_required
@teacher_required
def question_update(request, exam_pk, q_pk):
    exam = get_object_or_404(Exam, pk=exam_pk, created_by=request.user)
    q = get_object_or_404(Question, pk=q_pk, exam=exam)
    if request.method == 'POST':
        data = json.loads(request.body)
        q.question_type = data.get('question_type', q.question_type)
        q.text = data.get('text', q.text)
        q.options = data.get('options', q.options)
        q.correct_answer = data.get('correct_answer', q.correct_answer)
        q.points = float(data.get('points', q.points))
        q.save()
        return JsonResponse({'ok': True})
    return JsonResponse({'error': 'POST only'}, status=405)


@login_required
@teacher_required
@require_POST
def question_delete(request, exam_pk, q_pk):
    exam = get_object_or_404(Exam, pk=exam_pk, created_by=request.user)
    q = get_object_or_404(Question, pk=q_pk, exam=exam)
    q.delete()
    return JsonResponse({'ok': True})


# ── Preview file đề thi ──────────────────────────────────
@login_required
def exam_preview_content(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    # Giáo viên hoặc học sinh được phép preview nếu đề đang mở
    if not request.user.is_teacher and exam.status != Exam.STATUS_PUBLISHED:
        return HttpResponseForbidden()
    return JsonResponse({'html': exam.html_content})


# ════════════════════════════════════════════════
#   MODULE 3 — Giao diện thi + Anti-tab
# ════════════════════════════════════════════════

from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

@login_required
def exam_take(request, pk):
    """Trang bắt đầu / làm bài thi của học sinh."""
    exam = get_object_or_404(Exam, pk=pk, status=Exam.STATUS_PUBLISHED)

    # Kiểm tra đã có attempt chưa
    attempt, created = ExamAttempt.objects.get_or_create(
        exam=exam, student=request.user,
        defaults={'status': ExamAttempt.STATUS_IN_PROGRESS}
    )

    # Nếu đã nộp → redirect kết quả
    if attempt.status in (ExamAttempt.STATUS_SUBMITTED, ExamAttempt.STATUS_AUTO_SUBMITTED):
        return redirect('exam_result', pk=pk)

    questions = list(exam.questions.all().order_by('order'))
    if exam.shuffle_questions:
        import random
        random.shuffle(questions)

    # Tính thời gian còn lại
    elapsed = (timezone.now() - attempt.started_at).total_seconds()
    remaining_seconds = max(0, exam.duration_minutes * 60 - int(elapsed))

    return render(request, 'exams/exam_take.html', {
        'exam': exam,
        'attempt': attempt,
        'questions': questions,
        'remaining_seconds': remaining_seconds,
        'answers': attempt.answers,  # answers đã lưu (nếu có)
    })


@login_required
@require_POST
def exam_autosave(request, pk):
    """AJAX: Lưu đáp án tạm thời trong khi thi."""
    exam = get_object_or_404(Exam, pk=pk)
    attempt = get_object_or_404(ExamAttempt, exam=exam, student=request.user,
                                 status=ExamAttempt.STATUS_IN_PROGRESS)
    data = json.loads(request.body)
    attempt.answers = data.get('answers', {})
    attempt.save(update_fields=['answers'])
    return JsonResponse({'ok': True})


@login_required
@require_POST
def exam_submit(request, pk):
    """Nộp bài — tính điểm và lưu kết quả."""
    exam = get_object_or_404(Exam, pk=pk)
    attempt = get_object_or_404(ExamAttempt, exam=exam, student=request.user,
                                 status=ExamAttempt.STATUS_IN_PROGRESS)
    data = json.loads(request.body)
    answers = data.get('answers', {})
    auto = data.get('auto', False)

    # Chấm điểm
    questions = exam.questions.all()
    total_points = sum(q.points for q in questions)
    earned = 0.0
    result_detail = {}

    for q in questions:
        student_ans = str(answers.get(str(q.id), '')).strip().upper()
        correct = str(q.correct_answer).strip().upper()
        is_correct = student_ans == correct
        if is_correct:
            earned += q.points
        result_detail[str(q.id)] = {
            'student': answers.get(str(q.id), ''),
            'correct': q.correct_answer,
            'is_correct': is_correct,
            'points': q.points,
            'earned': q.points if is_correct else 0,
            'text': q.text[:80],
            'type': q.question_type,
        }

    score = round((earned / total_points * 10), 2) if total_points > 0 else 0

    attempt.answers = answers
    attempt.score = score
    attempt.status = ExamAttempt.STATUS_AUTO_SUBMITTED if auto else ExamAttempt.STATUS_SUBMITTED
    attempt.submitted_at = timezone.now()
    attempt.save()

    # ── Google Sheets export (async-safe: chạy trong thread riêng) ──
    import threading
    from .sheets import export_attempt as _export
    threading.Thread(target=_export, args=(attempt,), daemon=True).start()

    # Lưu chi tiết vào session để hiển thị kết quả
    request.session[f'result_{pk}'] = {
        'score': score,
        'earned': earned,
        'total_points': total_points,
        'detail': result_detail,
        'auto': auto,
        'tab_violations': attempt.tab_violations,
    }

    return JsonResponse({'ok': True, 'score': score, 'redirect': f'/exams/{pk}/result/'})


@login_required
@require_POST
def exam_tab_violation(request, pk):
    """AJAX: Ghi nhận vi phạm chuyển tab."""
    exam = get_object_or_404(Exam, pk=pk)
    attempt = get_object_or_404(ExamAttempt, exam=exam, student=request.user,
                                 status=ExamAttempt.STATUS_IN_PROGRESS)
    attempt.tab_violations += 1
    attempt.save(update_fields=['tab_violations'])
    return JsonResponse({
        'violations': attempt.tab_violations,
        'max': exam.max_tab_warnings,
        'force_submit': attempt.tab_violations >= exam.max_tab_warnings,
    })


@login_required
def exam_result(request, pk):
    """Trang kết quả sau khi nộp bài."""
    exam = get_object_or_404(Exam, pk=pk)
    attempt = get_object_or_404(ExamAttempt, exam=exam, student=request.user)

    if attempt.status == ExamAttempt.STATUS_IN_PROGRESS:
        return redirect('exam_take', pk=pk)

    result = request.session.get(f'result_{pk}')
    if not result:
        # Tính lại nếu không có trong session
        questions = exam.questions.all()
        total_points = sum(q.points for q in questions)
        earned = 0.0
        detail = {}
        for q in questions:
            student_ans = str(attempt.answers.get(str(q.id), '')).strip().upper()
            correct = str(q.correct_answer).strip().upper()
            is_correct = student_ans == correct
            if is_correct:
                earned += q.points
            detail[str(q.id)] = {
                'student': attempt.answers.get(str(q.id), ''),
                'correct': q.correct_answer,
                'is_correct': is_correct,
                'points': q.points,
                'earned': q.points if is_correct else 0,
                'text': q.text[:80],
                'type': q.question_type,
            }
        result = {
            'score': attempt.score,
            'earned': earned,
            'total_points': total_points,
            'detail': detail,
            'auto': attempt.status == ExamAttempt.STATUS_AUTO_SUBMITTED,
            'tab_violations': attempt.tab_violations,
        }

    passed = (attempt.score or 0) >= exam.passing_score
    return render(request, 'exams/exam_result.html', {
        'exam': exam,
        'attempt': attempt,
        'result': result,
        'passed': passed,
    })


# ════════════════════════════════════════════════
#   MODULE 5 — Google Sheets Management Views
# ════════════════════════════════════════════════

@login_required
@teacher_required
@require_POST
def sheets_sync_exam(request, pk):
    """Sync toàn bộ kết quả 1 đề thi lên Sheets (manual trigger)."""
    from .sheets import export_all_attempts
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    count = export_all_attempts(exam)
    return JsonResponse({'ok': True, 'count': count, 'exam': exam.title})


@login_required
@teacher_required
def sheets_status(request):
    """Kiểm tra kết nối Google Sheets."""
    import os
    sheet_id   = os.getenv('GOOGLE_SHEETS_ID', '')
    creds_path = os.getenv('GOOGLE_SHEETS_CREDENTIALS_JSON', '')
    configured = bool(sheet_id and creds_path and os.path.exists(creds_path))

    sheet_url = f'https://docs.google.com/spreadsheets/d/{sheet_id}' if sheet_id else ''
    return JsonResponse({
        'configured': configured,
        'sheet_url': sheet_url,
        'creds_path': creds_path,
        'sheet_id': sheet_id[:20] + '...' if sheet_id else '',
    })


# ════════════════════════════════════════════════
#   MODULE 6 — Dashboard báo cáo giáo viên
# ════════════════════════════════════════════════

@login_required
@teacher_required
def teacher_dashboard(request):
    """Dashboard tổng quan cho giáo viên."""
    from .analytics import get_teacher_overview
    data = get_teacher_overview(request.user)
    exams = Exam.objects.filter(created_by=request.user).prefetch_related('attempts', 'questions')
    return render(request, 'exams/teacher_dashboard.html', {
        'data': data,
        'user': request.user,
        'exams': exams,
    })


@login_required
@teacher_required
def exam_analytics(request, pk):
    """Phân tích chi tiết 1 đề thi."""
    from .analytics import get_exam_analytics
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    analytics = get_exam_analytics(exam)
    return render(request, 'exams/exam_analytics.html', {
        'exam': exam,
        'analytics': analytics,
    })


@login_required
@teacher_required
def analytics_api(request, pk):
    """API JSON trả về chart data cho đề thi."""
    from .analytics import get_exam_analytics
    exam = get_object_or_404(Exam, pk=pk, created_by=request.user)
    data = get_exam_analytics(exam)
    if not data:
        return JsonResponse({'empty': True})
    return JsonResponse({
        'score_dist': data['score_dist'],
        'q_stats': data['q_stats'],
        'summary': {
            'total': data['total'], 'avg': data['avg'],
            'pass_rate': data['pass_rate'], 'hi': data['hi'], 'lo': data['lo'],
        }
    })
