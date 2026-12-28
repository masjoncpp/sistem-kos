import os
from pathlib import Path

from celery.schedules import crontab
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-default-development-key")

# Secret penanda tangan JWT dan masa berlaku access token.
# Nilai fallback hanya untuk pengembangan lokal, di lingkungan
# nyata JWT_SECRET wajib diisi nilai acak yang panjang lewat .env.
JWT_SECRET = os.getenv(
    "JWT_SECRET", "dev-only-change-me-please-set-a-long-random-JWT_SECRET"
)
JWT_ACCESS_MINUTES = int(os.getenv("JWT_ACCESS_MINUTES", "30"))

# Secret HMAC untuk verifikasi webhook simulator gateway.
# Nilai fallback hanya untuk pengembangan lokal.
SIMULATOR_HMAC_SECRET = os.getenv(
    "SIMULATOR_HMAC_SECRET", "dev-only-change-me-simulator-secret"
)

# Nomor WhatsApp pemilik (opsional). Kosongkan jika belum diisi;
# dapat juga diatur lewat ParameterSistem kunci NOMOR_WHATSAPP.
WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "").strip()

DEBUG = True

INTERNAL_IPS = ["127.0.0.1"]

ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "debug_toolbar",
    "accounts",
    "kamar",
    "tagihan",
    "tiket",
    "laporan",
]

MIDDLEWARE = [
    "debug_toolbar.middleware.DebugToolbarMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME"),
        "USER": os.environ.get("DB_USER"),
        "PASSWORD": os.environ.get("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST", "db"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.Pengguna"

# Redis sebagai cache dan session store.
# REDIS_URL dipakai cache default (database 1). Hostname redis
# adalah nama service Compose, di luar Docker isi lewat .env.
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/1")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "TIMEOUT": 300,
        "KEY_PREFIX": "kos",
    },
    # Alias sessions dipisahkan (database 2) agar penghapusan
    # cache kamar tidak menghapus session pengguna.
    "sessions": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("REDIS_SESSIONS_URL", "redis://redis:6379/2"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "KEY_PREFIX": "kos_session",
    },
}

# Session Django disimpan di Redis (alias sessions).
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "sessions"
SESSION_COOKIE_AGE = 1800

# Celery memakai Redis database 0 sebagai broker dan backend.
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND", "redis://redis:6379/0"
)
CELERY_TIMEZONE = "Asia/Jakarta"
CELERY_BEAT_SCHEDULE = {
    "buat-tagihan-h-min-7": {
        "task": "config.tasks.buat_tagihan_bulanan",
        "schedule": crontab(hour=7, minute=0),
        "kwargs": {"hanya_h_min_7": True},
    },
    "kirim-pengingat-jatuh-tempo": {
        "task": "config.tasks.kirim_pengingat",
        "schedule": crontab(minute=0),
    },
    "tandai-tagihan-terlambat": {
        "task": "config.tasks.tandai_terlambat",
        "schedule": crontab(hour=0, minute=5),
    },
}

# Login halaman web memakai session auth Django.
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard_pemilik"
LOGOUT_REDIRECT_URL = "katalog"

LANGUAGE_CODE = "id"

TIME_ZONE = "Asia/Jakarta"

USE_I18N = True

USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
