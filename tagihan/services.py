"""Layanan tagihan dan pengingat yang dipakai Celery dan
management command secara bersama-sama (BR-01).

Tagihan dibuat H-7 sebelum jatuh tempo. Jatuh tempo adalah
tanggal 1 pada bulan periode tagihan. Pengingat dibuat untuk
H-3, H-1, hari H, dan H+1.
"""

from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from kamar.models import Hunian
from tagihan.models import JadwalPengingat, Notifikasi, Tagihan


def _periode_berikut(hari_ini=None):
    today = hari_ini or timezone.now().date()
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


def buat_tagihan_periode_berikut(hari_ini=None, hanya_h_min_7=False):
    """Buat tagihan periode berikut untuk semua hunian aktif."""
    today = hari_ini or timezone.now().date()
    awal = _periode_berikut(today)
    if hanya_h_min_7 and (awal - today).days != 7:
        return 0
    periode = awal.strftime("%Y-%m")
    dibuat = 0
    with transaction.atomic():
        for hunian in Hunian.objects.filter(aktif=True).select_related(
            "penghuni", "kamar"
        ):
            _, created = Tagihan.objects.get_or_create(
                penghuni=hunian.penghuni,
                kamar=hunian.kamar,
                periode=periode,
                defaults={
                    "hunian": hunian,
                    "jumlah": hunian.kamar.harga_bulanan,
                    "jatuh_tempo": awal,
                },
            )
            if created:
                dibuat += 1
                _buat_jadwal_pengingat(
                    Tagihan.objects.get(
                        penghuni=hunian.penghuni,
                        kamar=hunian.kamar,
                        periode=periode,
                    )
                )
    return dibuat


def _buat_jadwal_pengingat(tagihan):
    if tagihan.status == Tagihan.Status.LUNAS:
        return
    jatuh = tagihan.jatuh_tempo
    for jenis, selisih in [
        (JadwalPengingat.Jenis.H_MIN_3, -3),
        (JadwalPengingat.Jenis.H_MIN_1, -1),
        (JadwalPengingat.Jenis.H, 0),
        (JadwalPengingat.Jenis.H_PLUS_1, 1),
    ]:
        waktu = datetime.combine(
            jatuh + timedelta(days=selisih), time(8, 0)
        )
        JadwalPengingat.objects.get_or_create(
            tagihan=tagihan,
            jenis=jenis,
            defaults={
                "dijadwalkan_pada": timezone.make_aware(waktu),
            },
        )


def buat_pengingat_jatuh_tempo():
    """Kirim pengingat yang waktunya sudah tiba sebagai notifikasi."""
    sekarang = timezone.now()
    terkirim = 0
    for jadwal in (
        JadwalPengingat.objects.filter(
            terkirim=False, dijadwalkan_pada__lte=sekarang
        )
        .exclude(tagihan__status=Tagihan.Status.LUNAS)
        .select_related("tagihan__penghuni", "tagihan__kamar")
    ):
        tagihan = jadwal.tagihan
        Notifikasi.objects.create(
            penerima=tagihan.penghuni,
            judul=f"Pengingat tagihan {tagihan.periode}",
            pesan=(
                f"Tagihan kamar {tagihan.kamar.nomor} periode "
                f"{tagihan.periode} sebesar Rp{tagihan.jumlah:,} "
                f"jatuh tempo {tagihan.jatuh_tempo}."
            ),
            jenis=Notifikasi.Jenis.TAGIHAN,
        )
        jadwal.terkirim = True
        jadwal.terkirim_pada = sekarang
        jadwal.save(update_fields=["terkirim", "terkirim_pada"])
        terkirim += 1
    return terkirim


def tandai_tagihan_terlambat():
    """Ubah tagihan Menunggu yang lewat jatuh tempo jadi Terlambat."""
    hari_ini = timezone.now().date()
    diubah = Tagihan.objects.filter(
        status=Tagihan.Status.MENUNGGU, jatuh_tempo__lt=hari_ini
    ).update(status=Tagihan.Status.TERLAMBAT)
    return diubah
