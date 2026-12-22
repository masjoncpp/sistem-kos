"""Tugas terjadwal Celery untuk tagihan dan pengingat (BR-01).

Tugas di sini memanggil fungsi layanan yang sama dengan
management command di tagihan, supaya hasil Celery dan hasil
perintah manual selalu sama.
"""

from celery import shared_task


@shared_task
def buat_tagihan_bulanan(hanya_h_min_7=False):
    """Buat tagihan periode berikut untuk semua hunian aktif."""
    from tagihan.services import buat_tagihan_periode_berikut

    return buat_tagihan_periode_berikut(hanya_h_min_7=hanya_h_min_7)


@shared_task
def kirim_pengingat():
    """Buat pengingat H-3, H-1, H, dan H+1 untuk tagihan aktif."""
    from tagihan.services import buat_pengingat_jatuh_tempo

    return buat_pengingat_jatuh_tempo()


@shared_task
def tandai_terlambat():
    """Ubah tagihan yang melewati jatuh tempo menjadi Terlambat."""
    from tagihan.services import tandai_tagihan_terlambat

    return tandai_tagihan_terlambat()
