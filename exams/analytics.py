"""
Analytics engine — tính toán báo cáo cho dashboard giáo viên.
"""
from django.db.models import Avg, Max, Min, Count, Q
from django.utils import timezone
from datetime import timedelta


def get_teacher_overview(teacher):
    """Tổng quan dashboard giáo viên."""
    from .models import Exam, ExamAttempt

    exams = Exam.objects.filter(created_by=teacher)
    attempts = ExamAttempt.objects.filter(
        exam__created_by=teacher,
        status__in=['submitted', 'auto_submitted'],
        score__isnull=False,
    )

    agg = attempts.aggregate(
        avg_score=Avg('score'),
        total=Count('id'),
    )

    passed = attempts.filter(score__gte=5.0).count()  # default pass >= 5
    pass_rate = round(passed / agg['total'] * 100, 1) if agg['total'] else 0

    # Activity: lượt thi 7 ngày gần nhất
    seven_days = []
    today = timezone.now().date()
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = attempts.filter(submitted_at__date=day).count()
        seven_days.append({'date': day.strftime('%d/%m'), 'count': count})

    # Top 5 học sinh điểm cao
    top_students = (
        attempts.values('student__first_name', 'student__last_name', 'student__email')
        .annotate(avg=Avg('score'), total=Count('id'))
        .order_by('-avg')[:5]
    )

    # Vi phạm gần nhất
    violations = attempts.filter(tab_violations__gt=0).order_by('-submitted_at')[:5]

    return {
        'total_exams': exams.count(),
        'published_exams': exams.filter(status='published').count(),
        'total_attempts': agg['total'],
        'avg_score': round(agg['avg_score'] or 0, 2),
        'pass_rate': pass_rate,
        'seven_days': seven_days,
        'top_students': list(top_students),
        'recent_violations': violations,
    }


def get_exam_analytics(exam):
    """Phân tích chi tiết cho 1 đề thi."""
    from .models import ExamAttempt

    attempts = ExamAttempt.objects.filter(
        exam=exam,
        status__in=['submitted', 'auto_submitted'],
        score__isnull=False,
    ).select_related('student')

    if not attempts.exists():
        return None

    agg = attempts.aggregate(
        avg=Avg('score'),
        hi=Max('score'),
        lo=Min('score'),
        total=Count('id'),
    )

    passed = attempts.filter(score__gte=exam.passing_score).count()
    auto_submitted = attempts.filter(status='auto_submitted').count()

    # Score distribution: 0-2, 2-4, 4-6, 6-8, 8-10
    buckets = [0, 0, 0, 0, 0]
    labels  = ['0–2', '2–4', '4–6', '6–8', '8–10']
    for a in attempts:
        idx = min(int(a.score // 2), 4)
        buckets[idx] += 1

    # Per-question accuracy
    questions = list(exam.questions.all().order_by('order'))
    q_stats = []
    for q in questions:
        correct = 0
        answered = 0
        for a in attempts:
            student_ans = str(a.answers.get(str(q.id), '')).strip().upper()
            if student_ans:
                answered += 1
                if student_ans == str(q.correct_answer).strip().upper():
                    correct += 1
        q_stats.append({
            'order': q.order,
            'text': q.text[:60],
            'type': q.get_question_type_display(),
            'correct': correct,
            'answered': answered,
            'total': attempts.count(),
            'accuracy': round(correct / attempts.count() * 100) if attempts.count() else 0,
        })

    # Student list with scores
    student_rows = []
    for a in attempts.order_by('-score'):
        student_rows.append({
            'name': a.student.get_full_name() or a.student.email,
            'email': a.student.email,
            'score': a.score,
            'passed': a.score >= exam.passing_score,
            'violations': a.tab_violations,
            'auto': a.status == 'auto_submitted',
            'submitted_at': a.submitted_at,
        })

    return {
        'total': agg['total'],
        'avg': round(agg['avg'] or 0, 2),
        'hi': agg['hi'],
        'lo': agg['lo'],
        'passed': passed,
        'failed': agg['total'] - passed,
        'pass_rate': round(passed / agg['total'] * 100, 1),
        'auto_submitted': auto_submitted,
        'score_dist': {'labels': labels, 'values': buckets},
        'q_stats': q_stats,
        'student_rows': student_rows,
    }
