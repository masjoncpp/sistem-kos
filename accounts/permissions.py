"""Pemeriksaan hak akses berbasis peran (RBAC).

Aturan mengikuti pola Modul 7 dan Modul 8, dengan peran
PEMILIK menggantikan ADMIN, PENJAGA sebagai pengelola
harian, dan PENGHUNI sebagai pengguna biasa.
"""

from ninja.errors import HttpError


def require_roles(user, *roles):
    if user.role not in roles:
        raise HttpError(403, "Forbidden")


def is_pengelola(user):
    """Pemilik atau penjaga boleh mengelola data operasional."""
    return user.role in ("PEMILIK", "PENJAGA")


def require_pengelola(user):
    if not is_pengelola(user):
        raise HttpError(403, "Forbidden")


def is_penghuni_aktif(user):
    """True bila pengguna punya satu hunian aktif (BR-03)."""
    from kamar.models import Hunian

    return Hunian.objects.filter(penghuni=user, aktif=True).exists()


def hunian_aktif(user):
    """Hunian aktif pengguna, atau None bila tidak ada."""
    from kamar.models import Hunian

    return Hunian.objects.filter(penghuni=user, aktif=True).first()
