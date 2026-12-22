"""Halaman web tagihan dan simulator gateway."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import is_pengelola
from tagihan import simulator_gateway
from tagihan.models import Tagihan, TransaksiPembayaran


@login_required
def tagihan_page(request):
    user = request.user
    if is_pengelola(user):
        daftar = Tagihan.objects.select_related(
            "penghuni", "kamar"
        ).all()
    else:
        daftar = Tagihan.objects.select_related(
            "penghuni", "kamar"
        ).filter(penghuni=user)
    return render(request, "tagihan.html", {"tagihan_list": daftar})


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
