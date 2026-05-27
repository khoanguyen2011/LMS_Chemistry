"""
Production settings — Railway / Render
Import từ settings.py, ghi đè các giá trị cần thiết cho production.
"""
from .settings import *
import os
import dj_database_url

# ── Security ───────────────────────────────────────────────
DEBUG = False
SECRET_KEY = os.environ['SECRET_KEY']  # Bắt buộc phải có trong env

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '').split(',')
# Railway tự inject RAILWAY_PUBLIC_DOMAIN
railway_domain = os.getenv('RAILWAY_PUBLIC_DOMAIN', '')
if railway_domain:
    ALLOWED_HOSTS.append(railway_domain)

CSRF_TRUSTED_ORIGINS = [
    f'https://{h}' for h in ALLOWED_HOSTS if h
]

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# ── Database — Railway PostgreSQL ──────────────────────────
DATABASE_URL = os.getenv('DATABASE_URL', '')
if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }

# ── Static files ───────────────────────────────────────────
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# ── Media files — lưu local (Railway ephemeral disk) ───────
# Nếu muốn persistent, dùng Cloudflare R2 hoặc S3.
MEDIA_ROOT = '/app/media'

# ── Email (dùng cho allauth nếu cần) ──────────────────────
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# ── Logging ────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {'class': 'logging.StreamHandler'},
    },
    'root': {
        'handlers': ['console'],
        'level': os.getenv('LOG_LEVEL', 'INFO'),
    },
}

# ── Google Sheets credentials từ base64 env var ────────────
import base64 as _b64, tempfile as _tmp
_creds_b64 = os.getenv('GOOGLE_SHEETS_CREDENTIALS_B64', '')
if _creds_b64:
    _creds_data = _b64.b64decode(_creds_b64).decode()
    _tmp_file = _tmp.NamedTemporaryFile(delete=False, suffix='.json', mode='w')
    _tmp_file.write(_creds_data)
    _tmp_file.close()
    os.environ.setdefault('GOOGLE_SHEETS_CREDENTIALS_JSON', _tmp_file.name)
