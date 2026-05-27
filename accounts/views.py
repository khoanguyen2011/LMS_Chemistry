from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout


def login_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'accounts/login.html')


@login_required
def dashboard(request):
    context = {'user': request.user}
    if request.user.is_teacher:
        from exams.models import Exam, ExamAttempt
        exams = Exam.objects.filter(created_by=request.user)
        context['exams'] = exams
        context['total_attempts'] = ExamAttempt.objects.filter(exam__created_by=request.user).count()
    else:
        from exams.models import Exam, ExamAttempt
        available = Exam.objects.filter(status=Exam.STATUS_PUBLISHED)
        my_attempts = {a.exam_id: a for a in ExamAttempt.objects.filter(student=request.user)}
        context['available_exams'] = available
        context['my_attempts'] = my_attempts
    return render(request, 'accounts/dashboard.html', context)


def logout_view(request):
    logout(request)
    return redirect('login')
