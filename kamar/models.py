from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Kamar(models.Model):
    """Satu kamar di Kost Bapak Sugiono (10 kamar, ERD tabel kamar)."""

    class Status(models.TextChoices):
        KOSONG = "Kosong", "Kosong"
        TERISI = "Terisi", "Terisi"

    nomor = models.CharField(max_length=10, unique=True)
    tipe = models.CharField(max_length=50, default="Standar")
    harga_bulanan = models.PositiveIntegerField(default=550000)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.KOSONG,
    )
    fasilitas = models.TextField(
        blank=True,
        help_text="Daftar fasilitas dipisah koma, contoh: Kasur, Lemari, Meja, WiFi",
    )
    deskripsi = models.TextField(blank=True)
    foto = models.ImageField(upload_to="kamar/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nomor"]

    def __str__(self):
        return f"Kamar {self.nomor} ({self.status})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from kamar.cache_utils import invalidate_kamar_cache

        invalidate_kamar_cache(self.pk)

    def delete(self, *args, **kwargs):
        kamar_id = self.pk
        super().delete(*args, **kwargs)
        from kamar.cache_utils import invalidate_kamar_cache

        invalidate_kamar_cache(kamar_id)

    def daftar_fasilitas(self):
        if not self.fasilitas:
            return []
        return [item.strip() for item in self.fasilitas.split(",") if item.strip()]


class Hunian(models.Model):
    """Masa tinggal satu penghuni di satu kamar (ERD tabel hunian).

    BR-03: satu kamar hanya boleh punya satu penghuni aktif.
    BR-06: penghuni tidak boleh pindah atau mengakhiri hunian
    dalam 3 bulan pertama sejak tanggal masuk.
    """

    penghuni = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hunian",
    )
    kamar = models.ForeignKey(
        Kamar, on_delete=models.CASCADE, related_name="hunian"
    )
    tanggal_masuk = models.DateField()
    tanggal_berakhir = models.DateField(blank=True, null=True)
    aktif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["kamar"],
                condition=models.Q(aktif=True),
                name="satu_penghuni_aktif_per_kamar",
            ),
            models.UniqueConstraint(
                fields=["penghuni"],
                condition=models.Q(aktif=True),
                name="satu_hunian_aktif_per_penghuni",
            ),
        ]

    def __str__(self):
        return f"{self.penghuni.username} di Kamar {self.kamar.nomor}"

    def boleh_berakhir(self):
        """BR-06: hunian baru boleh diakhiri setelah 3 bulan."""
        return timezone.now().date() >= self.tanggal_masuk + timedelta(days=90)


class BookingSurvei(models.Model):
    """Permintaan survei kamar dari calon penghuni (proses 1.0).

    BR-04: konfirmasi booking paling lambat 24 jam sejak dibuat.
    """

    class Status(models.TextChoices):
        MENUNGGU = "Menunggu", "Menunggu"
        DIKONFIRMASI = "Dikonfirmasi", "Dikonfirmasi"
        DITOLAK = "Ditolak", "Ditolak"

    kamar = models.ForeignKey(
        Kamar, on_delete=models.CASCADE, related_name="booking"
    )
    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="booking",
    )
    nama = models.CharField(max_length=100)
    no_hp = models.CharField(max_length=20)
    tanggal_survai = models.DateTimeField()
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.MENUNGGU,
    )
    catatan = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    dikonfirmasi_pada = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking {self.nama} Kamar {self.kamar.nomor} ({self.status})"

    def masih_bisa_dikonfirmasi(self):
        """BR-04: batas konfirmasi 24 jam sejak booking dibuat."""
        return timezone.now() <= self.created_at + timedelta(hours=24)
