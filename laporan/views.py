"""Rekap dan ekspor laporan (proses 5.0).

Dashboard pemilik memakai session auth dan hanya boleh
dibuka pemilik atau penjaga. Rekap JSON dipakai grafik
dashboard, PDF dan CSV dipakai untuk unduhan laporan.
"""

import csv
import json

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone

from accounts.permissions import is_pengelola
from kamar.models import Kamar
from laporan.pdf import buat_pdf_rekap
from tagihan.models import Tagihan, TransaksiPembayaran
from tiket.models import TiketKomplain


def _data_rekap():
    total_kamar = Kamar.objects.count()
    kamar_terisi = Kamar.objects.filter(status="Terisi").count()
    pemasukan = (
        Tagihan.objects.filter(status="Lunas").aggregate(
            total=Sum("jumlah")
        )["total"]
        or 0
    )
    tagihan_menunggu = Tagihan.objects.filter(
        status__in=["Menunggu", "Terlambat", "Menunggu Verifikasi"]
    ).count()
    tiket_per_status = {
        row["status"]: row["jumlah"]
        for row in TiketKomplain.objects.values("status").annotate(
            jumlah=Count("id")
        )
    }
    pemasukan_bulanan = []
    for row in (
        Tagihan.objects.filter(status="Lunas")
        .values("periode")
        .annotate(total=Sum("jumlah"))
        .order_by("periode")
    ):
        pemasukan_bulanan.append(
            {"periode": row["periode"], "total": row["total"]}
        )
    return {
        "total_kamar": total_kamar,
        "kamar_terisi": kamar_terisi,
        "kamar_kosong": total_kamar - kamar_terisi,
        "pemasukan": pemasukan,
        "tagihan_menunggu": tagihan_menunggu,
        "tiket_per_status": tiket_per_status,
        "pemasukan_bulanan": pemasukan_bulanan,
        "tanggal": timezone.now().date().isoformat(),
    }


@login_required
def dashboard_pemilik(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    data = _data_rekap()
    pembayaran_terbaru = TransaksiPembayaran.objects.select_related(
        "tagihan__penghuni", "tagihan__kamar"
    ).order_by("-created_at")[:5]
    tiket_terbaru = TiketKomplain.objects.select_related(
        "penghuni", "kamar"
    ).order_by("-created_at")[:5]
    return render(
        request,
        "dashboard_pemilik.html",
        {
            "rekap": data,
            "grafik_pemasukan": json.dumps(data["pemasukan_bulanan"]),
            "pembayaran_terbaru": pembayaran_terbaru,
            "tiket_terbaru": tiket_terbaru,
        },
    )


@login_required
def rekap_pdf(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    data = _data_rekap()
    pdf_bytes = buat_pdf_rekap(data)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = (
        'attachment; filename="rekap-kos.pdf"'
    )
    return response


@login_required
def rekap_csv(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    data = _data_rekap()
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="rekap-kos.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(["Rekap Kost Bapak Sugiono", data["tanggal"]])
    writer.writerow(["Total kamar", data["total_kamar"]])
    writer.writerow(["Kamar terisi", data["kamar_terisi"]])
    writer.writerow(["Kamar kosong", data["kamar_kosong"]])
    writer.writerow(["Pemasukan lunas", data["pemasukan"]])
    writer.writerow(["Tagihan menunggu", data["tagihan_menunggu"]])
    writer.writerow([])
    writer.writerow(["Pemasukan per bulan"])
    writer.writerow(["Periode", "Total"])
    for row in data["pemasukan_bulanan"]:
        writer.writerow([row["periode"], row["total"]])
    return response


@login_required
def rekap_json(request):
    if not is_pengelola(request.user):
        return JsonResponse({"detail": "Forbidden"}, status=403)
    return JsonResponse(_data_rekap())
