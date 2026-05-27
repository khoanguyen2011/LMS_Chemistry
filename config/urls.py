from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import dashboard
from exams.views import teacher_dashboard

urlpatterns = [
    path('health/', health, name='health'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('dashboard/', dashboard, name='dashboard'),
    path('exams/', include('exams.urls')),
    path('', include('accounts.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


# Health check for Railway
from django.http import JsonResponse
def health(request):
    return JsonResponse({'status': 'ok'})
