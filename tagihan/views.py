"""Halaman web tagihan, pembayaran manual, verifikasi, dan simulator gateway."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import is_pengelola, is_penghuni_aktif
from tagihan import pembayaran_manual, simulator_gateway
from tagihan.models import (
    Notifikasi,
    ParameterSistem,
    Tagihan,
    TransaksiPembayaran,
)


def _info_rekening():
    kunci_daftar = ("REKENING_BANK", "NOMOR_REKENING", "NAMA_REKENING")
    hasil = {
        p.kunci: p.nilai
        for p in ParameterSistem.objects.filter(kunci__in=kunci_daftar)
    }
    return {
        "REKENING_BANK": hasil.get("REKENING_BANK", "-"),
        "NOMOR_REKENING": hasil.get("NOMOR_REKENING", "-"),
        "NAMA_REKENING": hasil.get("NAMA_REKENING", "-"),
    }


@login_required
def tagihan_page(request):
    user = request.user
    pengelola = is_pengelola(user)
    if pengelola:
        daftar = (
            Tagihan.objects.select_related("penghuni", "kamar")
            .prefetch_related("transaksi")
            .all()
        )
        transaksi_manual_list = (
            TransaksiPembayaran.objects.select_related(
                "tagihan__penghuni",
                "tagihan__kamar",
                "diverifikasi_oleh",
            )
            .exclude(metode=TransaksiPembayaran.Metode.SIMULATOR)
            .order_by("-created_at")
        )
        transaksi_saya = []
    else:
        daftar = (
            Tagihan.objects.select_related("penghuni", "kamar")
            .prefetch_related("transaksi")
            .filter(penghuni=user)
        )
        transaksi_manual_list = []
        transaksi_saya = (
            TransaksiPembayaran.objects.select_related("tagihan")
            .filter(tagihan__penghuni=user)
            .order_by("-created_at")
        )

    notifikasi_list = Notifikasi.objects.filter(penerima=user).order_by(
        "-created_at"
    )[:10]

    return render(
        request,
        "tagihan.html",
        {
            "tagihan_list": daftar,
            "is_pengelola_user": pengelola,
            "penghuni_aktif": is_penghuni_aktif(user),
            "rekening": _info_rekening(),
            "transaksi_manual_list": transaksi_manual_list,
            "transaksi_saya": transaksi_saya,
            "notifikasi_list": notifikasi_list,
        },
    )


@login_required
@require_POST
def bayar_manual_web(request, tagihan_id):
    tagihan = get_object_or_404(Tagihan, pk=tagihan_id)
    if tagihan.penghuni_id != request.user.pk or not is_penghuni_aktif(
        request.user
    ):
        return render(request, "403.html", status=403)
    if tagihan.status == Tagihan.Status.LUNAS:
        messages.error(request, "Tagihan sudah lunas.")
        return redirect("tagihan_page")
    if tagihan.status == Tagihan.Status.MENUNGGU_VERIFIKASI:
        messages.error(request, "Tagihan sedang menunggu verifikasi.")
        return redirect("tagihan_page")

    metode = request.POST.get("metode", "").strip()
    if metode not in (
        TransaksiPembayaran.Metode.MANUAL_TRANSFER,
        TransaksiPembayaran.Metode.MANUAL_QRIS,
    ):
        messages.error(
            request, "Metode harus Transfer Bank atau QRIS Statis."
        )
        return redirect("tagihan_page")

    bukti = request.FILES.get("bukti")
    if not bukti:
        messages.error(request, "Foto bukti pembayaran wajib diunggah.")
        return redirect("tagihan_page")

    pembayaran_manual.ajukan_bayar_manual(tagihan, metode, bukti)
    messages.success(
        request,
        f"Bukti pembayaran tagihan {tagihan.periode} berhasil diunggah "
        "dan menunggu verifikasi.",
    )
    return redirect("tagihan_page")


@login_required
@require_POST
def verifikasi_manual_web(request, transaksi_id):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    transaksi = get_object_or_404(TransaksiPembayaran, pk=transaksi_id)
    if transaksi.metode == TransaksiPembayaran.Metode.SIMULATOR:
        messages.error(
            request, "Pembayaran simulator hanya berubah lewat webhook."
        )
        return redirect("tagihan_page")
    if (
        transaksi.status
        != TransaksiPembayaran.Status.MENUNGGU_VERIFIKASI
    ):
        messages.error(request, "Transaksi sudah diproses.")
        return redirect("tagihan_page")

    aksi = request.POST.get("aksi", "").strip()
    alasan = request.POST.get("alasan", "").strip()
    if aksi not in ("terima", "tolak"):
        messages.error(request, "Aksi verifikasi tidak valid.")
        return redirect("tagihan_page")

    diterima = aksi == "terima"
    pembayaran_manual.verifikasi_bayar_manual(
        transaksi, diterima=diterima, oleh=request.user, alasan=alasan
    )
    if diterima:
        messages.success(
            request,
            f"Pembayaran {transaksi.order_id} diterima. Tagihan "
            f"{transaksi.tagihan.periode} menjadi Lunas.",
        )
    else:
        messages.success(
            request,
            f"Pembayaran {transaksi.order_id} ditolak. Tagihan "
            f"{transaksi.tagihan.periode} kembali Menunggu.",
        )
    return redirect("tagihan_page")


@login_required
@require_POST
def mulai_simulator_web(request, tagihan_id):
    tagihan = get_object_or_404(Tagihan, pk=tagihan_id)
    if tagihan.penghuni_id != request.user.pk or not is_penghuni_aktif(
        request.user
    ):
        return render(request, "403.html", status=403)
    if tagihan.status == Tagihan.Status.LUNAS:
        messages.error(request, "Tagihan sudah lunas.")
        return redirect("tagihan_page")
    if tagihan.status == Tagihan.Status.MENUNGGU_VERIFIKASI:
        messages.error(
            request,
            "Tagihan sedang menunggu verifikasi bukti pembayaran manual.",
        )
        return redirect("tagihan_page")
    transaksi = simulator_gateway.buat_pembayaran_simulator(tagihan)
    return redirect("simulator_bayar", order_id=transaksi.order_id)


def simulator_bayar(request, order_id):
    """Halaman simulasi gateway untuk satu order id.

    Penghuni memilih Berhasil atau Gagal, lalu simulator
    mengirim notifikasi bertanda tangan ke jalur webhook.
    """
    transaksi = get_object_or_404(
        TransaksiPembayaran, order_id=order_id
    )
    if request.method == "POST":
        berhasil = request.POST.get("hasil") == "berhasil"
        kode, isi = simulator_gateway.kirim_notifikasi_simulator(
            order_id, berhasil
        )
        return render(
            request,
            "simulator_hasil.html",
            {
                "transaksi": transaksi,
                "kode": kode,
                "isi": isi,
                "berhasil": berhasil,
            },
        )
    if transaksi.status == TransaksiPembayaran.Status.LUNAS:
        return redirect("tagihan_page")
    return render(
        request, "simulator_bayar.html", {"transaksi": transaksi}
    )
