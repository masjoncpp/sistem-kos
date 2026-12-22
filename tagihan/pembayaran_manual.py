"""Pembayaran manual dengan bukti transfer (tanpa Midtrans).

Alur: penghuni memilih Transfer Bank atau QRIS statis, sistem
menampilkan rekening atau QRIS milik pemilik beserta jumlah
yang harus dibayar, penghuni membayar lewat bank atau
e-wallet apa pun lalu mengunggah foto bukti transfer. Status
tagihan menjadi Menunggu Verifikasi sampai pemilik atau
penjaga menekan Terima atau Tolak.

Aturan BR-02: pembayaran luar sistem dicatat beserta
alasannya. Status Lunas pada jalur ini hanya berubah lewat
verifikasi manusia, bukan lewat perubahan manual.
"""

import secrets

from django.utils import timezone

from tagihan.models import Notifikasi, Tagihan, TransaksiPembayaran


def buat_order_id():
    """Order id unik untuk kunci idempotency pembayaran."""
    return "KOS-" + secrets.token_hex(6).upper()


def ajukan_bayar_manual(tagihan, metode, bukti=None):
    """Buat transaksi manual dan ubah tagihan jadi Menunggu Verifikasi."""
    transaksi = TransaksiPembayaran.objects.create(
        order_id=buat_order_id(),
        tagihan=tagihan,
        metode=metode,
        jumlah=tagihan.jumlah,
        bukti=bukti,
        status=TransaksiPembayaran.Status.MENUNGGU_VERIFIKASI,
    )
    tagihan.status = Tagihan.Status.MENUNGGU_VERIFIKASI
    tagihan.save(update_fields=["status"])
    return transaksi


def verifikasi_bayar_manual(transaksi, diterima, oleh, alasan=""):
    """Terima atau tolak bukti bayar manual.

    Diterima: transaksi dan tagihan menjadi Lunas.
    Ditolak: transaksi menjadi Ditolak, tagihan kembali Menunggu
    supaya penghuni bisa mengunggah bukti yang benar.
    """
    sekarang = timezone.now()
    transaksi.diverifikasi_oleh = oleh
    transaksi.diverifikasi_pada = sekarang
    transaksi.alasan_tolak = alasan
    tagihan = transaksi.tagihan
    if diterima:
        transaksi.status = TransaksiPembayaran.Status.LUNAS
        tagihan.status = Tagihan.Status.LUNAS
        tagihan.dibayar_pada = sekarang
        tagihan.save(update_fields=["status", "dibayar_pada"])
    else:
        transaksi.status = TransaksiPembayaran.Status.DITOLAK
        tagihan.status = Tagihan.Status.MENUNGGU
        tagihan.save(update_fields=["status"])
    transaksi.save(
        update_fields=[
            "status",
            "alasan_tolak",
            "diverifikasi_oleh",
            "diverifikasi_pada",
        ]
    )
    if diterima:
        Notifikasi.objects.create(
            penerima=tagihan.penghuni,
            judul=f"Pembayaran tagihan {tagihan.periode} diterima",
            pesan=(
                f"Pembayaran {transaksi.order_id} sebesar "
                f"Rp{transaksi.jumlah:,} telah diverifikasi dan tagihan Lunas."
            ),
            jenis=Notifikasi.Jenis.PEMBAYARAN,
        )
    else:
        catatan = f" Alasan: {alasan}." if alasan else ""
        Notifikasi.objects.create(
            penerima=tagihan.penghuni,
            judul=f"Pembayaran tagihan {tagihan.periode} ditolak",
            pesan=(
                f"Bukti pembayaran {transaksi.order_id} ditolak.{catatan} "
                "Silakan unggah ulang bukti pembayaran yang valid."
            ),
            jenis=Notifikasi.Jenis.PEMBAYARAN,
        )
    return transaksi
