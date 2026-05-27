from django.contrib import admin
from .models import Exam, Question, ExamAttempt

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0
    fields = ('order', 'question_type', 'text', 'correct_answer', 'points')

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by', 'status', 'question_count', 'duration_minutes', 'created_at')
    list_filter = ('status', 'file_type')
    search_fields = ('title', 'created_by__email')
    inlines = [QuestionInline]
    readonly_fields = ('html_content', 'created_at', 'updated_at')

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('exam', 'order', 'question_type', 'text', 'points')
    list_filter = ('question_type',)

@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'status', 'score', 'tab_violations', 'submitted_at')
    list_filter = ('status',)
    readonly_fields = ('answers', 'started_at', 'submitted_at')
