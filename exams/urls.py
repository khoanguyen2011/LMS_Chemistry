from django.urls import path
from . import views

urlpatterns = [
    # Teacher management
    path('', views.exam_list, name='exam_list'),
    path('create/', views.exam_create, name='exam_create'),
    path('<uuid:pk>/', views.exam_detail, name='exam_detail'),
    path('<uuid:pk>/edit/', views.exam_edit, name='exam_edit'),
    path('<uuid:pk>/publish/', views.exam_publish, name='exam_publish'),
    path('<uuid:pk>/delete/', views.exam_delete, name='exam_delete'),
    path('<uuid:pk>/preview-content/', views.exam_preview_content, name='exam_preview_content'),
    # Questions AJAX
    path('<uuid:exam_pk>/questions/add/', views.question_add, name='question_add'),
    path('<uuid:exam_pk>/questions/<int:q_pk>/update/', views.question_update, name='question_update'),
    path('<uuid:exam_pk>/questions/<int:q_pk>/delete/', views.question_delete, name='question_delete'),
    # Student — exam taking
    path('<uuid:pk>/take/', views.exam_take, name='exam_take'),
    path('<uuid:pk>/autosave/', views.exam_autosave, name='exam_autosave'),
    path('<uuid:pk>/submit/', views.exam_submit, name='exam_submit'),
    path('<uuid:pk>/tab-violation/', views.exam_tab_violation, name='exam_tab_violation'),
    path('<uuid:pk>/result/', views.exam_result, name='exam_result'),
    # Module 5 — Google Sheets
    path('<uuid:pk>/sheets-sync/', views.sheets_sync_exam, name='sheets_sync_exam'),
    path('sheets/status/', views.sheets_status, name='sheets_status'),
    # Module 6 — Analytics
    path('dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('<uuid:pk>/analytics/', views.exam_analytics, name='exam_analytics'),
    path('<uuid:pk>/analytics/api/', views.analytics_api, name='analytics_api'),
]
