from django import forms
from .models import Exam, Question


class ExamUploadForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = [
            'title', 'description', 'exam_file',
            'duration_minutes', 'max_tab_warnings',
            'shuffle_questions', 'show_result_immediately',
            'passing_score', 'open_time', 'close_time',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'VD: Kiểm tra Chương 3 — Liên kết hoá học',
                'class': 'form-input'
            }),
            'description': forms.Textarea(attrs={
                'rows': 3, 'class': 'form-input',
                'placeholder': 'Mô tả ngắn (không bắt buộc)'
            }),
            'exam_file': forms.FileInput(attrs={'class': 'file-input', 'accept': '.pdf,.docx,.doc,.html,.htm'}),
            'duration_minutes': forms.NumberInput(attrs={'class': 'form-input', 'min': 5, 'max': 300}),
            'max_tab_warnings': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'max': 5}),
            'passing_score': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5', 'min': 0, 'max': 10}),
            'open_time': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
            'close_time': forms.DateTimeInput(attrs={'class': 'form-input', 'type': 'datetime-local'}),
        }
        labels = {
            'title': 'Tên đề thi',
            'description': 'Mô tả',
            'exam_file': 'File đề thi',
            'duration_minutes': 'Thời gian làm bài (phút)',
            'max_tab_warnings': 'Số lần cảnh báo tối đa trước khi tự nộp',
            'shuffle_questions': 'Đảo ngẫu nhiên thứ tự câu hỏi',
            'show_result_immediately': 'Hiện kết quả ngay sau nộp bài',
            'passing_score': 'Điểm đạt (thang 10)',
            'open_time': 'Mở từ',
            'close_time': 'Đóng lúc',
        }

    def clean_exam_file(self):
        f = self.cleaned_data.get('exam_file')
        if f:
            ext = f.name.rsplit('.', 1)[-1].lower()
            if ext not in ('pdf', 'docx', 'doc', 'html', 'htm'):
                raise forms.ValidationError('Chỉ chấp nhận file PDF, Word (.docx) hoặc HTML.')
            if f.size > 20 * 1024 * 1024:  # 20MB
                raise forms.ValidationError('File không được vượt quá 20MB.')
        return f


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_type', 'text', 'options', 'correct_answer', 'points', 'order']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 2, 'class': 'form-input'}),
            'correct_answer': forms.TextInput(attrs={'class': 'form-input'}),
            'points': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.5', 'min': 0}),
            'order': forms.NumberInput(attrs={'class': 'form-input', 'min': 0}),
        }
