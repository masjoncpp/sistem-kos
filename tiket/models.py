from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import models
from django.utils import timezone


TRANSISI_STATUS_DIIZINKAN = {
    "Open": ("In Progress", "Closed"),
    "In Progress": ("Closed",),
    "Closed": (),
}


class SLATiket(models.Model):
    """Batas SLA per prioritas (BR-01).

    Tinggi 2 jam respons dan 24 jam selesai.
    Sedang 8 jam respons dan 72 jam selesai.
    Rendah 24 jam respons dan 168 jam selesai.
    """

    class Prioritas(models.TextChoices):
        TINGGI = "Tinggi", "Tinggi"
        SEDANG = "Sedang", "Sedang"
        RENDAH = "Rendah", "Rendah"

    prioritas = models.CharField(
        max_length=10, choices=Prioritas.choices, unique=True
    )
    respons_jam = models.PositiveIntegerField()
    selesai_jam = models.PositiveIntegerField()

    def __str__(self):
        return (
            f"SLA {self.prioritas}: {self.respons_jam} jam respons, "
            f"{self.selesai_jam} jam selesai"
        )


class TiketKomplain(models.Model):
    """Aduan fasilitas dari penghuni aktif (proses 4.0, BR-03)."""

    class Prioritas(models.TextChoices):
        TINGGI = "Tinggi", "Tinggi"
        SEDANG = "Sedang", "Sedang"
        RENDAH = "Rendah", "Rendah"

    class Status(models.TextChoices):
        OPEN = "Open", "Open"
        IN_PROGRESS = "In Progress", "In Progress"
        CLOSED = "Closed", "Closed"

    nomor = models.CharField(max_length=20, unique=True, blank=True)
    penghuni = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tiket",
    )
    kamar = models.ForeignKey(
        "kamar.Kamar", on_delete=models.CASCADE, related_name="tiket"
    )
    hunian = models.ForeignKey(
        "kamar.Hunian",
        on_delete=models.SET_NULL,
        related_name="tiket",
        blank=True,
        null=True,
    )
    judul = models.CharField(max_length=150)
    deskripsi = models.TextField()
    prioritas = models.CharField(
        max_length=10,
        choices=Prioritas.choices,
        default=Prioritas.SEDANG,
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.OPEN,
    )
    sla_respons_jam = models.PositiveIntegerField(default=8)
    sla_selesai_jam = models.PositiveIntegerField(default=72)
    sla_deadline = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ditutup_pada = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.nomor} {self.judul} ({self.status})"

    @property
    def batas_respons(self):
        if not self.created_at:
            return None
        return self.created_at + timedelta(hours=self.sla_respons_jam)

    @property
    def melewati_sla(self):
        if self.status == self.Status.CLOSED or not self.sla_deadline:
            return False
        return timezone.now() > self.sla_deadline

    def save(self, *args, **kwargs):
        if not self.sla_deadline:
            sla = SLATiket.objects.filter(
                prioritas=self.prioritas
            ).first()
            if sla:
                self.sla_respons_jam = sla.respons_jam
                self.sla_selesai_jam = sla.selesai_jam
            else:
                peta = {
                    "Tinggi": (2, 24),
                    "Sedang": (8, 72),
                    "Rendah": (24, 168),
                }
                respons, selesai = peta.get(
                    self.prioritas, (8, 72)
                )
                self.sla_respons_jam = respons
                self.sla_selesai_jam = selesai
            self.sla_deadline = timezone.now() + timedelta(
                hours=self.sla_selesai_jam
            )
        super().save(*args, **kwargs)
        if not self.nomor:
            self.nomor = f"TKT-{self.pk:04d}"
            super().save(update_fields=["nomor"])


def beritahu_pengelola_tiket_baru(tiket):
    from tagihan.models import Notifikasi

    pengguna_model = get_user_model()
    for pengelola in pengguna_model.objects.filter(
        role__in=("PEMILIK", "PENJAGA"), is_active=True
    ):
        Notifikasi.objects.create(
            penerima=pengelola,
            judul=f"Tiket baru {tiket.nomor}",
            pesan=(
                f"Tiket '{tiket.judul}' (prioritas {tiket.prioritas}) "
                "menunggu penanganan."
            ),
            jenis=Notifikasi.Jenis.TIKET,
        )


class TindakLanjut(models.Model):
    """Catatan penanganan tiket oleh pemilik atau penjaga."""

    tiket = models.ForeignKey(
        TiketKomplain,
        on_delete=models.CASCADE,
        related_name="tindak_lanjut",
    )
    penulis = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tindak_lanjut",
    )
    pesan = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Tindak lanjut {self.tiket.nomor} oleh {self.penulis.username}"


class LogInsidenKehilangan(models.Model):
    """Log insiden kehilangan (BR-05, append-only).

    Log hanya boleh ditambah, tidak boleh dihapus. Admin
    menonaktifkan tombol hapus untuk model ini.
    """

    class Status(models.TextChoices):
        DILAPORKAN = "Dilaporkan", "Dilaporkan"
        DIPROSES = "Diproses", "Diproses"
        SELESAI = "Selesai", "Selesai"

    pelapor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="log_insiden",
    )
    kamar = models.ForeignKey(
        "kamar.Kamar",
        on_delete=models.CASCADE,
        related_name="log_insiden",
    )
    judul = models.CharField(max_length=150)
    deskripsi = models.TextField()
    tanggal_kejadian = models.DateField()
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.DILAPORKAN,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Insiden {self.judul} di Kamar {self.kamar.nomor}"

    def delete(self, *args, **kwargs):
        raise PermissionDenied(
            "Log insiden hanya boleh ditambah, tidak boleh dihapus (BR-05)."
        )


class CatatanLogInsiden(models.Model):
    """Catatan tambahan pada satu log insiden."""

    log = models.ForeignKey(
        LogInsidenKehilangan,
        on_delete=models.CASCADE,
        related_name="catatan",
    )
    penulis = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="catatan_insiden",
    )
    catatan = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Catatan {self.log_id} oleh {self.penulis.username}"

    def delete(self, *args, **kwargs):
        raise PermissionDenied(
            "Log insiden hanya boleh ditambah, tidak boleh dihapus (BR-05)."
        )


class DetailBarangHilang(models.Model):
    """Rincian barang hilang pada satu log insiden."""

    log = models.ForeignKey(
        LogInsidenKehilangan,
        on_delete=models.CASCADE,
        related_name="barang_hilang",
    )
    nama_barang = models.CharField(max_length=100)
    ciri = models.TextField(blank=True)
    perkiraan_nilai = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.nama_barang} pada log {self.log_id}"

    def delete(self, *args, **kwargs):
        raise PermissionDenied(
            "Log insiden hanya boleh ditambah, tidak boleh dihapus (BR-05)."
        )
