from django.db import models
from django.conf import settings
import uuid

class Exam(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Nháp'),
        (STATUS_PUBLISHED, 'Đang mở'),
        (STATUS_CLOSED, 'Đã đóng'),
    ]

    FILE_TYPE_PDF = 'pdf'
    FILE_TYPE_WORD = 'word'
    FILE_TYPE_HTML = 'html'
    FILE_TYPE_CHOICES = [
        (FILE_TYPE_PDF, 'PDF'),
        (FILE_TYPE_WORD, 'Word (.docx)'),
        (FILE_TYPE_HTML, 'HTML'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, verbose_name='Tên đề thi')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='created_exams', verbose_name='Giáo viên'
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_DRAFT)

    # File đề thi
    exam_file = models.FileField(upload_to='exams/files/', verbose_name='File đề thi')
    file_type = models.CharField(max_length=5, choices=FILE_TYPE_CHOICES)
    html_content = models.TextField(blank=True, verbose_name='Nội dung HTML (cache)')

    # Cài đặt thi
    duration_minutes = models.PositiveIntegerField(default=45, verbose_name='Thời gian (phút)')
    max_tab_warnings = models.PositiveIntegerField(default=2, verbose_name='Số lần cảnh báo tối đa')
    shuffle_questions = models.BooleanField(default=False, verbose_name='Đảo câu hỏi')
    show_result_immediately = models.BooleanField(default=True, verbose_name='Hiện kết quả ngay')
    passing_score = models.FloatField(default=5.0, verbose_name='Điểm đạt')

    # Thời gian mở/đóng
    open_time = models.DateTimeField(null=True, blank=True, verbose_name='Mở từ')
    close_time = models.DateTimeField(null=True, blank=True, verbose_name='Đóng lúc')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Đề thi'
        verbose_name_plural = 'Đề thi'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def question_count(self):
        return self.questions.count()


class Question(models.Model):
    TYPE_MULTIPLE_CHOICE = 'mc'   # Trắc nghiệm
    TYPE_TRUE_FALSE = 'tf'        # Đúng / Sai
    TYPE_SHORT_ANSWER = 'sa'      # Trả lời ngắn
    TYPE_CHOICES = [
        (TYPE_MULTIPLE_CHOICE, 'Trắc nghiệm'),
        (TYPE_TRUE_FALSE, 'Đúng / Sai'),
        (TYPE_SHORT_ANSWER, 'Trả lời ngắn'),
    ]

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    order = models.PositiveIntegerField(default=0, verbose_name='Thứ tự')
    question_type = models.CharField(max_length=3, choices=TYPE_CHOICES)
    text = models.TextField(verbose_name='Nội dung câu hỏi')
    points = models.FloatField(default=1.0, verbose_name='Điểm')

    # Trắc nghiệm: options dạng JSON list
    options = models.JSONField(default=list, blank=True)
    # Đáp án đúng
    correct_answer = models.TextField(verbose_name='Đáp án')

    class Meta:
        verbose_name = 'Câu hỏi'
        ordering = ['order']

    def __str__(self):
        return f"[{self.get_question_type_display()}] {self.text[:60]}"


class ExamAttempt(models.Model):
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_SUBMITTED = 'submitted'
    STATUS_AUTO_SUBMITTED = 'auto_submitted'
    STATUS_CHOICES = [
        (STATUS_IN_PROGRESS, 'Đang làm'),
        (STATUS_SUBMITTED, 'Đã nộp'),
        (STATUS_AUTO_SUBMITTED, 'Tự động nộp (vi phạm)'),
    ]

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attempts'
    )
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_IN_PROGRESS)
    answers = models.JSONField(default=dict)  # {question_id: answer}
    score = models.FloatField(null=True, blank=True)
    tab_violations = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Lượt thi'
        unique_together = ('exam', 'student')

    def __str__(self):
        return f"{self.student} — {self.exam}"
