"""Pengaturan test lokal untuk proyek kos.

Dipakai persis seperti yang ditulis README:

    python manage.py test --settings=config.test_settings

Bedanya dengan settings utama: database memakai SQLite di memori
supaya test jalan tanpa PostgreSQL, dan cache memakai LocMemCache
supaya test jalan tanpa Redis. Tidak ada yang berubah soal
aturan bisnis, model, atau autentikasi. File ini hanya untuk test,
bukan untuk menjalankan server.
"""

from config.settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "kos-test-cache",
    },
    "sessions": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "kos-test-sessions",
    },
}

CELERY_TASK_ALWAYS_EAGER = True

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
