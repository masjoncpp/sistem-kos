from django.contrib.auth.models import AbstractUser
from django.db import models


class Pengguna(AbstractUser):
    """Pengguna sistem dengan satu peran (BR-03 dan Modul 7).

    PEMILIK mengelola seluruh data dan memverifikasi pembayaran.
    PENJAGA membantu pemilik, mengelola kamar, booking, dan tiket.
    PENGHUNI adalah penghuni aktif atau calon penghuni yang sudah
    punya akun, hanya boleh melihat dan mengubah datanya sendiri.
    """

    class Role(models.TextChoices):
        PEMILIK = "PEMILIK", "Pemilik"
        PENJAGA = "PENJAGA", "Penjaga"
        PENGHUNI = "PENGHUNI", "Penghuni"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PENGHUNI,
    )
    no_hp = models.CharField(max_length=20, blank=True)
    alamat = models.TextField(blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_pemilik(self):
        return self.role == self.Role.PEMILIK

    @property
    def is_penjaga(self):
        return self.role == self.Role.PENJAGA

    @property
    def is_penghuni(self):
        return self.role == self.Role.PENGHUNI
