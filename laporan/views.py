"""Rekap bulanan, dashboard pemilik, dan ekspor laporan (proses 5.0).

Dashboard pemilik dan rekap bulanan memakai session auth dan hanya
boleh dibuka pengelola (PEMILIK atau PENJAGA). Rekap JSON dipakai
grafik dashboard, sedangkan PDF dan CSV memakai data rekap yang sama.
"""

import csv
import json
import re
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Exists, OuterRef, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone

from accounts.permissions import is_pengelola
from kamar.models import Kamar
from laporan.pdf import buat_pdf_rekap
from laporan.templatetags.format_id import format_persen, format_rupiah
from tagihan.models import Notifikasi, Tagihan, TransaksiPembayaran
from tiket.models import TiketKomplain

POLA_PERIODE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _validasi_periode(periode_raw):
    """Kembalikan string YYYY-MM bila valid, atau None untuk semua periode."""
    if not periode_raw:
        return None
    nilai = str(periode_raw).strip()
    if not nilai or nilai.lower() == "semua":
        return None
    if POLA_PERIODE.match(nilai):
        return nilai
    return None


def _periode_berjalan():
    return timezone.localdate().strftime("%Y-%m")


def _daftar_periode_tersedia(periode_aktif):
    periode_set = set(
        Tagihan.objects.values_list("periode", flat=True).distinct()
    )
    periode_set.add(periode_aktif)
    return sorted(periode_set, reverse=True)


def _data_rekap(periode=None):
    periode_bersih = _validasi_periode(periode)
    periode_ini = _periode_berjalan()
    sekarang = timezone.now()

    total_kamar = Kamar.objects.count()
    kamar_terisi = Kamar.objects.filter(status=Kamar.Status.TERISI).count()
    kamar_kosong = total_kamar - kamar_terisi
    okupansi_persen = (
        round((kamar_terisi / total_kamar) * 100, 1) if total_kamar else 0.0
    )
    kosong_persen = (
        round((kamar_kosong / total_kamar) * 100, 1) if total_kamar else 0.0
    )

    tagihan_qs = Tagihan.objects.all()
    if periode_bersih:
        tagihan_qs = tagihan_qs.filter(periode=periode_bersih)

    tagihan_lunas_qs = tagihan_qs.filter(status=Tagihan.Status.LUNAS)
    pemasukan = tagihan_lunas_qs.aggregate(total=Sum("jumlah"))["total"] or 0

    tx_manual = TransaksiPembayaran.objects.filter(
        tagihan_id=OuterRef("pk"),
        status=TransaksiPembayaran.Status.LUNAS,
        metode__in=(
            TransaksiPembayaran.Metode.MANUAL_TRANSFER,
            TransaksiPembayaran.Metode.MANUAL_QRIS,
        ),
    )
    tx_simulator = TransaksiPembayaran.objects.filter(
        tagihan_id=OuterRef("pk"),
        status=TransaksiPembayaran.Status.LUNAS,
        metode=TransaksiPembayaran.Metode.SIMULATOR,
    )
    lunas_manual_qs = tagihan_lunas_qs.filter(Exists(tx_manual))
    lunas_simulator_qs = tagihan_lunas_qs.filter(Exists(tx_simulator))

    pemasukan_manual = (
        lunas_manual_qs.aggregate(total=Sum("jumlah"))["total"] or 0
    )
    pemasukan_simulator = (
        lunas_simulator_qs.aggregate(total=Sum("jumlah"))["total"] or 0
    )
    transaksi_manual_lunas = lunas_manual_qs.count()
    transaksi_simulator_lunas = lunas_simulator_qs.count()
    pemasukan_lainnya = max(
        0, pemasukan - pemasukan_manual - pemasukan_simulator
    )

    pemasukan_bulan_berjalan = (
        Tagihan.objects.filter(
            status=Tagihan.Status.LUNAS, periode=periode_ini
        ).aggregate(total=Sum("jumlah"))["total"]
        or 0
    )
    pemasukan_total = (
        Tagihan.objects.filter(status=Tagihan.Status.LUNAS).aggregate(
            total=Sum("jumlah")
        )["total"]
        or 0
    )

    tagihan_per_status = {
        Tagihan.Status.LUNAS: 0,
        Tagihan.Status.MENUNGGU: 0,
        Tagihan.Status.MENUNGGU_VERIFIKASI: 0,
        Tagihan.Status.TERLAMBAT: 0,
    }
    for row in tagihan_qs.values("status").annotate(jumlah=Count("id")):
        tagihan_per_status[row["status"]] = row["jumlah"]

    tagihan_menunggu = (
        tagihan_per_status[Tagihan.Status.MENUNGGU]
        + tagihan_per_status[Tagihan.Status.MENUNGGU_VERIFIKASI]
        + tagihan_per_status[Tagihan.Status.TERLAMBAT]
    )
    tagihan_total = sum(tagihan_per_status.values())

    tiket_qs = TiketKomplain.objects.all()
    if periode_bersih:
        tahun, bulan = map(int, periode_bersih.split("-"))
        zona = timezone.get_current_timezone()
        awal_bulan = timezone.make_aware(
            datetime(tahun, bulan, 1, 0, 0, 0), zona
        )
        if bulan == 12:
            akhir_bulan = timezone.make_aware(
                datetime(tahun + 1, 1, 1, 0, 0, 0), zona
            )
        else:
            akhir_bulan = timezone.make_aware(
                datetime(tahun, bulan + 1, 1, 0, 0, 0), zona
            )
        tiket_qs = tiket_qs.filter(
            created_at__gte=awal_bulan, created_at__lt=akhir_bulan
        )

    tiket_per_status = {
        TiketKomplain.Status.OPEN: 0,
        TiketKomplain.Status.IN_PROGRESS: 0,
        TiketKomplain.Status.CLOSED: 0,
    }
    for row in tiket_qs.values("status").annotate(jumlah=Count("id")):
        tiket_per_status[row["status"]] = row["jumlah"]

    tiket_total = sum(tiket_per_status.values())
    tiket_lewat_sla = (
        tiket_qs.exclude(status=TiketKomplain.Status.CLOSED)
        .filter(sla_deadline__isnull=False, sla_deadline__lt=sekarang)
        .count()
    )

    pemasukan_bulanan = [
        {"periode": row["periode"], "total": row["total"]}
        for row in (
            tagihan_lunas_qs.values("periode")
            .annotate(total=Sum("jumlah"))
            .order_by("periode")
        )
    ]

    return {
        "periode": periode_bersih,
        "periode_label": periode_bersih or "Semua Periode",
        "periode_berjalan": periode_ini,
        "total_kamar": total_kamar,
        "kamar_terisi": kamar_terisi,
        "kamar_kosong": kamar_kosong,
        "okupansi_persen": okupansi_persen,
        "kosong_persen": kosong_persen,
        "okupansi_persen_teks": format_persen(okupansi_persen),
        "kosong_persen_teks": format_persen(kosong_persen),
        "pemasukan": pemasukan,
        "pemasukan_manual": pemasukan_manual,
        "pemasukan_simulator": pemasukan_simulator,
        "pemasukan_lainnya": pemasukan_lainnya,
        "transaksi_manual_lunas": transaksi_manual_lunas,
        "transaksi_simulator_lunas": transaksi_simulator_lunas,
        "pemasukan_bulan_berjalan": pemasukan_bulan_berjalan,
        "pemasukan_total": pemasukan_total,
        "tagihan_menunggu": tagihan_menunggu,
        "tagihan_per_status": tagihan_per_status,
        "tagihan_lunas": tagihan_per_status[Tagihan.Status.LUNAS],
        "tagihan_menunggu_bayar": tagihan_per_status[Tagihan.Status.MENUNGGU],
        "tagihan_menunggu_verifikasi": tagihan_per_status[
            Tagihan.Status.MENUNGGU_VERIFIKASI
        ],
        "tagihan_terlambat": tagihan_per_status[Tagihan.Status.TERLAMBAT],
        "tagihan_total": tagihan_total,
        "tiket_per_status": tiket_per_status,
        "tiket_open": tiket_per_status[TiketKomplain.Status.OPEN],
        "tiket_in_progress": tiket_per_status[
            TiketKomplain.Status.IN_PROGRESS
        ],
        "tiket_closed": tiket_per_status[TiketKomplain.Status.CLOSED],
        "tiket_total": tiket_total,
        "tiket_lewat_sla": tiket_lewat_sla,
        "pemasukan_bulanan": pemasukan_bulanan,
        "tanggal": timezone.localdate().isoformat(),
    }


@login_required
def dashboard_pemilik(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    data = _data_rekap()
    tagihan_terbaru = Tagihan.objects.select_related(
        "penghuni", "kamar"
    ).order_by("-created_at", "-id")[:5]
    pembayaran_terbaru = TransaksiPembayaran.objects.select_related(
        "tagihan__penghuni", "tagihan__kamar"
    ).order_by("-created_at")[:5]
    tiket_terbaru = TiketKomplain.objects.select_related(
        "penghuni", "kamar"
    ).order_by("-created_at")[:5]
    notifikasi_terbaru = Notifikasi.objects.select_related(
        "penerima"
    ).order_by("-created_at")[:5]
    return render(
        request,
        "dashboard_pemilik.html",
        {
            "rekap": data,
            "grafik_pemasukan": json.dumps(data["pemasukan_bulanan"]),
            "grafik_okupansi": json.dumps(
                {
                    "terisi": data["kamar_terisi"],
                    "kosong": data["kamar_kosong"],
                }
            ),
            "tagihan_terbaru": tagihan_terbaru,
            "pembayaran_terbaru": pembayaran_terbaru,
            "tiket_terbaru": tiket_terbaru,
            "notifikasi_terbaru": notifikasi_terbaru,
        },
    )


@login_required
def rekap_bulanan(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)

    periode_aktif = _periode_berjalan()
    daftar_periode = _daftar_periode_tersedia(periode_aktif)
    periode_raw = request.GET.get("periode")

    if periode_raw is None:
        periode_terpilih = periode_aktif
        periode_filter = periode_aktif
    else:
        periode_valid = _validasi_periode(periode_raw)
        if periode_valid:
            periode_terpilih = periode_valid
            periode_filter = periode_valid
            if periode_valid not in daftar_periode:
                daftar_periode = sorted(
                    set(daftar_periode) | {periode_valid}, reverse=True
                )
        else:
            periode_terpilih = "semua"
            periode_filter = None

    data = _data_rekap(periode=periode_filter)
    tagihan_periode = Tagihan.objects.select_related(
        "penghuni", "kamar"
    ).prefetch_related("transaksi")
    if periode_filter:
        tagihan_periode = tagihan_periode.filter(periode=periode_filter)
    tagihan_periode = tagihan_periode.order_by("kamar__nomor", "-periode")

    return render(
        request,
        "rekap_bulanan.html",
        {
            "rekap": data,
            "daftar_periode": daftar_periode,
            "periode_terpilih": periode_terpilih,
            "tagihan_periode": tagihan_periode,
        },
    )


@login_required
def rekap_pdf(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    periode = _validasi_periode(request.GET.get("periode"))
    data = _data_rekap(periode=periode)
    pdf_bytes = buat_pdf_rekap(data)
    nama_file = f"rekap-kos-{periode}.pdf" if periode else "rekap-kos.pdf"
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{nama_file}"'
    return response


@login_required
def rekap_csv(request):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    periode = _validasi_periode(request.GET.get("periode"))
    data = _data_rekap(periode=periode)
    nama_file = f"rekap-kos-{periode}.csv" if periode else "rekap-kos.csv"
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{nama_file}"'
    writer = csv.writer(response)
    writer.writerow(
        ["Rekap Kost Bapak Sugiono", data["periode_label"], data["tanggal"]]
    )
    writer.writerow(["Total kamar", data["total_kamar"]])
    writer.writerow(
        [
            "Kamar terisi",
            data["kamar_terisi"],
            data["okupansi_persen_teks"],
        ]
    )
    writer.writerow(
        [
            "Kamar kosong",
            data["kamar_kosong"],
            data["kosong_persen_teks"],
        ]
    )
    writer.writerow(["Pemasukan lunas", data["pemasukan"], format_rupiah(data["pemasukan"])])
    writer.writerow(["Pemasukan manual", data["pemasukan_manual"]])
    writer.writerow(["Pemasukan simulator", data["pemasukan_simulator"]])
    writer.writerow(["Tagihan Lunas", data["tagihan_per_status"]["Lunas"]])
    writer.writerow(["Tagihan Menunggu", data["tagihan_per_status"]["Menunggu"]])
    writer.writerow(
        [
            "Tagihan Menunggu Verifikasi",
            data["tagihan_per_status"]["Menunggu Verifikasi"],
        ]
    )
    writer.writerow(
        ["Tagihan Terlambat", data["tagihan_per_status"]["Terlambat"]]
    )
    writer.writerow(["Tiket Open", data["tiket_per_status"]["Open"]])
    writer.writerow(
        ["Tiket In Progress", data["tiket_per_status"]["In Progress"]]
    )
    writer.writerow(["Tiket Closed", data["tiket_per_status"]["Closed"]])
    writer.writerow(["Tiket Lewat SLA", data["tiket_lewat_sla"]])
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
    periode = _validasi_periode(request.GET.get("periode"))
    return JsonResponse(_data_rekap(periode=periode))
