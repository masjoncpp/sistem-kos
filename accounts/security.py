"""Membuat JWT untuk autentikasi REST API.

Token hanya berisi identitas (sub = ID pengguna) dan masa
berlaku (iat, exp). Token tidak menentukan izin, izin tetap
diperiksa pada setiap endpoint (RBAC, lihat permissions.py).
"""

from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings


def create_access_token(user):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.pk),
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_ACCESS_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
