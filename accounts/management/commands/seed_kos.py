"""Data demo Kost Bapak Sugiono.

Dijalankan dengan python manage.py seed_kos.
Perintah ini idempotent, jadi aman dijalankan dua kali.
Akun demo:
- pemilik dengan kata sandi pemilik123 (PEMILIK)
- penjaga dengan kata sandi penjaga123 (PENJAGA)
- budi dengan kata sandi budi123 (PENGHUNI, menghuni Kamar 01)
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from kamar.models import Hunian, Kamar
from tagihan.models import (
    ParameterSistem,
    Tagihan,
    TransaksiPembayaran,
)
from tagihan.pembayaran_manual import buat_order_id
from tiket.models import SLATiket

User = get_user_model()


class Command(BaseCommand):
    help = "Isi data demo Kost Bapak Sugiono (10 kamar dan akun demo)"

    def handle(self, *args, **options):
        self.stdout.write("Mengisi data demo Kost Bapak Sugiono...")

        pemilik = self._buat_pengguna(
            "pemilik", "pemilik123", User.Role.PEMILIK, is_staff=True
        )
        self._buat_pengguna(
            "penjaga", "penjaga123", User.Role.PENJAGA, is_staff=True
        )
        budi = self._buat_pengguna(
            "budi", "budi123", User.Role.PENGHUNI
        )

        fasilitas = "Kasur, Lemari, Meja, Kursi, WiFi, Kamar mandi dalam"
        for nomor in range(1, 11):
            Kamar.objects.get_or_create(
                nomor=f"{nomor:02d}",
                defaults={
                    "tipe": "Standar",
                    "harga_bulanan": 550000,
                    "status": Kamar.Status.KOSONG,
                    "fasilitas": fasilitas,
                    "deskripsi": (
                        f"Kamar {nomor:02d} Kost Bapak Sugiono, "
                        "luas dan terang, dekat kampus."
                    ),
                },
            )
        self.stdout.write("- 10 kamar dibuat atau diverifikasi")

        kamar_01 = Kamar.objects.get(nomor="01")
        hunian, _ = Hunian.objects.get_or_create(
            penghuni=budi,
            kamar=kamar_01,
            aktif=True,
            defaults={"tanggal_masuk": date(2026, 9, 1)},
        )
        kamar_01.status = Kamar.Status.TERISI
        kamar_01.save(update_fields=["status"])
        self.stdout.write("- Budi menghuni Kamar 01")

        tagihan_lunas, _ = Tagihan.objects.get_or_create(
            penghuni=budi,
            kamar=kamar_01,
            periode="2026-11",
            defaults={
                "hunian": hunian,
                "jumlah": 550000,
                "jatuh_tempo": date(2026, 11, 5),
                "status": Tagihan.Status.LUNAS,
                "dibayar_pada": timezone.make_aware(
                    timezone.datetime(2026, 11, 3, 10, 0)
                ),
            },
        )
        TransaksiPembayaran.objects.get_or_create(
            tagihan=tagihan_lunas,
            metode=TransaksiPembayaran.Metode.MANUAL_TRANSFER,
            defaults={
                "order_id": buat_order_id(),
                "jumlah": 550000,
                "status": TransaksiPembayaran.Status.LUNAS,
            },
        )
        Tagihan.objects.get_or_create(
            penghuni=budi,
            kamar=kamar_01,
            periode="2026-12",
            defaults={
                "hunian": hunian,
                "jumlah": 550000,
                "jatuh_tempo": date(2026, 12, 28),
                "status": Tagihan.Status.MENUNGGU,
            },
        )
        self.stdout.write(
            "- 2 tagihan contoh dibuat (satu Lunas, satu Menunggu)"
        )

        for prioritas, respons, selesai in [
            ("Tinggi", 2, 24),
            ("Sedang", 8, 72),
            ("Rendah", 24, 168),
        ]:
            SLATiket.objects.get_or_create(
                prioritas=prioritas,
                defaults={
                    "respons_jam": respons,
                    "selesai_jam": selesai,
                },
            )
        self.stdout.write("- SLA tiket dibuat")

        for kunci, nilai, keterangan in [
            (
                "TARIF_BULANAN",
                "550000",
                "Tarif sewa satu kamar per bulan",
            ),
            (
                "REKENING_BANK",
                "BCA",
                "Bank rekening pembayaran manual",
            ),
            (
                "NOMOR_REKENING",
                "1234567890",
                "Nomor rekening pemilik, ganti dengan nomor asli",
            ),
            (
                "NAMA_REKENING",
                "Bapak Sugiono",
                "Nama pemilik rekening",
            ),
        ]:
            ParameterSistem.objects.get_or_create(
                kunci=kunci,
                defaults={"nilai": nilai, "keterangan": keterangan},
            )
        self.stdout.write("- Parameter sistem dibuat")
        self.stdout.write(
            self.style.SUCCESS("Data demo berhasil dibuat.")
        )

    def _buat_pengguna(
        self, username, password, role, is_staff=False
    ):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "role": role,
                "is_staff": is_staff,
                "is_superuser": role == User.Role.PEMILIK,
            },
        )
        if created:
            user.set_password(password)
            user.save()
        return user
