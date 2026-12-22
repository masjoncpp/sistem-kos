"""Simulator gateway lokal pengganti Midtrans.

Simulator ini meniru alur pembayaran digital: penghuni
menekan Bayar Sekarang lalu diarahkan ke halaman simulasi
yang bentuknya meniru halaman pembayaran, memilih Berhasil
atau Gagal, lalu simulator mengirim notifikasi ke webhook
dengan tanda tangan HMAC-SHA512. Webhook memakai jalur
verifikasi yang sama seperti gateway asli: periksa tanda
tangan, cocokkan order_id dan jumlah, lalu terapkan
idempotency supaya notifikasi yang sama tidak diproses dua
kali. Status Lunas hanya berubah lewat webhook yang
terverifikasi, tidak boleh diubah manual.

Fungsi proses_notifikasi dipakai dua arah: endpoint webhook
HTTP dan halaman simulasi memanggil fungsi yang sama,
sehingga bukti verifikasi berlaku untuk keduanya.
"""

import hashlib
import hmac
import json
import secrets

from django.conf import settings
from django.utils import timezone

from tagihan.models import Notifikasi, Tagihan, TransaksiPembayaran

HEADER_TANDA_TANGAN = "X-Simulator-Signature"


def buat_tanda_tangan(payload_bytes):
    """HMAC-SHA512 atas isi body mentah dengan secret simulator."""
    rahasia = settings.SIMULATOR_HMAC_SECRET.encode()
    return "sha512=" + hmac.new(
        rahasia, payload_bytes, hashlib.sha512
    ).hexdigest()


def verifikasi_tanda_tangan(payload_bytes, tanda_tangan):
    """True bila tanda tangan cocok, False bila tidak cocok."""
    if not tanda_tangan:
        return False
    diharapkan = buat_tanda_tangan(payload_bytes)
    return hmac.compare_digest(diharapkan, tanda_tangan)


def buat_pembayaran_simulator(tagihan):
    """Buat transaksi simulator dan kembalikan order id-nya."""
    return TransaksiPembayaran.objects.create(
        order_id="KOS-" + secrets.token_hex(6).upper(),
        tagihan=tagihan,
        metode=TransaksiPembayaran.Metode.SIMULATOR,
        jumlah=tagihan.jumlah,
        status=TransaksiPembayaran.Status.MENUNGGU_VERIFIKASI,
    )


def kirim_notifikasi_simulator(order_id, berhasil):
    """Simulasikan pengiriman notifikasi gateway ke webhook.

    Fungsi ini membangun payload, menandatanganinya, lalu
    memanggil proses_notifikasi yang sama dengan endpoint
    webhook. Dipakai halaman simulasi setelah penghuni
    memilih Berhasil atau Gagal.
    """
    payload = {
        "order_id": order_id,
        "status": "settlement" if berhasil else "deny",
        "transaction_id": "SIM-" + secrets.token_hex(6).upper(),
    }
    payload_bytes = json.dumps(payload).encode()
    tanda_tangan = buat_tanda_tangan(payload_bytes)
    return proses_notifikasi(payload_bytes, tanda_tangan)


def proses_notifikasi(payload_bytes, tanda_tangan):
    """Proses satu notifikasi gateway secara idempotent.

    Kembalian berupa tuple (kode_http, isi).
    403 bila tanda tangan salah, 404 bila order tidak ada,
    200 bila berhasil atau bila notifikasi sudah diproses.
    """
    if not verifikasi_tanda_tangan(payload_bytes, tanda_tangan):
        return 403, {"detail": "Tanda tangan tidak valid"}
    try:
        payload = json.loads(payload_bytes.decode())
    except (ValueError, UnicodeDecodeError):
        return 400, {"detail": "Isi notifikasi tidak valid"}
    order_id = payload.get("order_id")
    if not order_id:
        return 400, {"detail": "order_id tidak ada"}
    try:
        transaksi = TransaksiPembayaran.objects.select_related(
            "tagihan"
        ).get(order_id=order_id)
    except TransaksiPembayaran.DoesNotExist:
        return 404, {"detail": "order_id tidak ditemukan"}
    if transaksi.status == TransaksiPembayaran.Status.LUNAS:
        return 200, {"detail": "Notifikasi sudah diproses"}
    if payload.get("status") != "settlement":
        transaksi.status = TransaksiPembayaran.Status.GAGAL
        transaksi.referensi_eksternal = payload.get(
            "transaction_id", ""
        )
        transaksi.save(
            update_fields=["status", "referensi_eksternal"]
        )
        return 200, {"detail": "Pembayaran gagal dicatat"}
    if transaksi.jumlah != transaksi.tagihan.jumlah:
        return 400, {"detail": "Jumlah tidak cocok"}
    sekarang = timezone.now()
    transaksi.status = TransaksiPembayaran.Status.LUNAS
    transaksi.referensi_eksternal = payload.get(
        "transaction_id", ""
    )
    transaksi.save(update_fields=["status", "referensi_eksternal"])
    tagihan = transaksi.tagihan
    tagihan.status = Tagihan.Status.LUNAS
    tagihan.dibayar_pada = sekarang
    tagihan.save(update_fields=["status", "dibayar_pada"])
    Notifikasi.objects.create(
        penerima=tagihan.penghuni,
        judul=f"Pembayaran simulator {tagihan.periode} lunas",
        pesan=(
            f"Pembayaran order {transaksi.order_id} sebesar "
            f"Rp{transaksi.jumlah:,} berhasil diverifikasi."
        ),
        jenis=Notifikasi.Jenis.PEMBAYARAN,
    )
    return 200, {"detail": "Pembayaran lunas"}
