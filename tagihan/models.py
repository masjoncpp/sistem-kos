from django.conf import settings
from django.db import models


class Tagihan(models.Model):
    """Tagihan sewa bulanan satu penghuni (proses 2.0, BR-01).

    Tagihan dibuat H-7 sebelum jatuh tempo. Status berubah
    menjadi Terlambat bila melewati jatuh tempo tanpa bayar.
    """

    class Status(models.TextChoices):
        MENUNGGU = "Menunggu", "Menunggu"
        MENUNGGU_VERIFIKASI = "Menunggu Verifikasi", "Menunggu Verifikasi"
        LUNAS = "Lunas", "Lunas"
        TERLAMBAT = "Terlambat", "Terlambat"

    penghuni = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tagihan",
    )
    kamar = models.ForeignKey(
        "kamar.Kamar", on_delete=models.CASCADE, related_name="tagihan"
    )
    hunian = models.ForeignKey(
        "kamar.Hunian",
        on_delete=models.SET_NULL,
        related_name="tagihan",
        blank=True,
        null=True,
    )
    periode = models.CharField(
        max_length=7, help_text="Periode YYYY-MM, contoh 2026-12"
    )
    jumlah = models.PositiveIntegerField(default=550000)
    jatuh_tempo = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.MENUNGGU,
    )
    dibayar_pada = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-jatuh_tempo"]
        constraints = [
            models.UniqueConstraint(
                fields=["penghuni", "kamar", "periode"],
                name="satu_tagihan_per_periode",
            ),
        ]

    def __str__(self):
        return (
            f"Tagihan {self.periode} Kamar {self.kamar.nomor} "
            f"({self.status})"
        )


class TransaksiPembayaran(models.Model):
    """Satu percobaan bayar untuk satu tagihan (proses 3.0).

    order_id unik dipakai sebagai kunci idempotency webhook
    simulator, supaya satu notifikasi tidak diproses dua kali.
    """

    class Metode(models.TextChoices):
        MANUAL_TRANSFER = "MANUAL_TRANSFER", "Transfer Bank"
        MANUAL_QRIS = "MANUAL_QRIS", "QRIS Statis"
        SIMULATOR = "SIMULATOR", "Simulator Gateway"

    class Status(models.TextChoices):
        MENUNGGU_VERIFIKASI = "Menunggu Verifikasi", "Menunggu Verifikasi"
        LUNAS = "Lunas", "Lunas"
        DITOLAK = "Ditolak", "Ditolak"
        GAGAL = "Gagal", "Gagal"

    order_id = models.CharField(max_length=40, unique=True)
    tagihan = models.ForeignKey(
        Tagihan, on_delete=models.CASCADE, related_name="transaksi"
    )
    metode = models.CharField(
        max_length=20,
        choices=Metode.choices,
    )
    jumlah = models.PositiveIntegerField()
    bukti = models.ImageField(
        upload_to="bukti_bayar/", blank=True, null=True
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.MENUNGGU_VERIFIKASI,
    )
    referensi_eksternal = models.CharField(max_length=100, blank=True)
    alasan_tolak = models.TextField(blank=True)
    diverifikasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="verifikasi_pembayaran",
        blank=True,
        null=True,
    )
    diverifikasi_pada = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_id} ({self.status})"


class Notifikasi(models.Model):
    """Notifikasi di dalam aplikasi untuk penghuni dan pengelola."""

    class Jenis(models.TextChoices):
        TAGIHAN = "TAGIHAN", "Tagihan"
        PEMBAYARAN = "PEMBAYARAN", "Pembayaran"
        TIKET = "TIKET", "Tiket"
        SISTEM = "SISTEM", "Sistem"

    penerima = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifikasi",
    )
    judul = models.CharField(max_length=150)
    pesan = models.TextField()
    jenis = models.CharField(
        max_length=20,
        choices=Jenis.choices,
        default=Jenis.SISTEM,
    )
    dibaca = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.judul} untuk {self.penerima.username}"


class JadwalPengingat(models.Model):
    """Jadwal pengingat tagihan H-3, H-1, H, dan H+1 (BR-01)."""

    class Jenis(models.TextChoices):
        H_MIN_3 = "H-3", "H-3"
        H_MIN_1 = "H-1", "H-1"
        H = "H", "Hari H"
        H_PLUS_1 = "H+1", "H+1"

    tagihan = models.ForeignKey(
        Tagihan, on_delete=models.CASCADE, related_name="pengingat"
    )
    jenis = models.CharField(max_length=5, choices=Jenis.choices)
    dijadwalkan_pada = models.DateTimeField()
    terkirim = models.BooleanField(default=False)
    terkirim_pada = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["dijadwalkan_pada"]
        constraints = [
            models.UniqueConstraint(
                fields=["tagihan", "jenis"],
                name="satu_pengingat_per_jenis",
            ),
        ]

    def __str__(self):
        return f"Pengingat {self.jenis} {self.tagihan}"


class ParameterSistem(models.Model):
    """Parameter yang bisa diubah pemilik tanpa mengubah kode."""

    kunci = models.CharField(max_length=50, unique=True)
    nilai = models.CharField(max_length=255)
    keterangan = models.TextField(blank=True)

    def __str__(self):
        return f"{self.kunci} = {self.nilai}"
