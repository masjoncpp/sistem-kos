"""Halaman web katalog, detail kamar, dan booking survei."""

from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import is_pengelola
from kamar.models import BookingSurvei, Kamar


def _parse_int(nilai):
    if not nilai:
        return None
    try:
        return int(str(nilai).strip())
    except ValueError:
        return None


def katalog(request):
    semua_kamar = list(Kamar.objects.all())
    total_kamar = len(semua_kamar)

    opsi_fasilitas = sorted(
        {
            item
            for kamar in semua_kamar
            for item in kamar.daftar_fasilitas()
        }
    )

    filter_status = request.GET.get("status", "").strip()
    filter_fasilitas = request.GET.get("fasilitas", "").strip()
    filter_harga_min = request.GET.get("harga_min", "").strip()
    filter_harga_maks = request.GET.get("harga_maks", "").strip()

    hasil = semua_kamar
    if filter_status:
        hasil = [
            k for k in hasil if k.status.lower() == filter_status.lower()
        ]
    if filter_fasilitas:
        cari = filter_fasilitas.lower()
        hasil = [k for k in hasil if cari in k.fasilitas.lower()]
    harga_min = _parse_int(filter_harga_min)
    if harga_min is not None:
        hasil = [k for k in hasil if k.harga_bulanan >= harga_min]
    harga_maks = _parse_int(filter_harga_maks)
    if harga_maks is not None:
        hasil = [k for k in hasil if k.harga_bulanan <= harga_maks]

    filter_aktif = any(
        [
            filter_status,
            filter_fasilitas,
            filter_harga_min,
            filter_harga_maks,
        ]
    )

    return render(
        request,
        "katalog.html",
        {
            "kamar_list": hasil,
            "total_kamar": total_kamar,
            "opsi_fasilitas": opsi_fasilitas,
            "filter_status": filter_status,
            "filter_fasilitas": filter_fasilitas,
            "filter_harga_min": filter_harga_min,
            "filter_harga_maks": filter_harga_maks,
            "filter_aktif": filter_aktif,
        },
    )


def detail_kamar(request, kamar_id):
    kamar = get_object_or_404(Kamar, pk=kamar_id)
    booking_saya = []
    if request.user.is_authenticated:
        booking_saya = BookingSurvei.objects.filter(
            kamar=kamar, dibuat_oleh=request.user
        ).order_by("-created_at")
    return render(
        request,
        "detail_kamar.html",
        {"kamar": kamar, "booking_saya": booking_saya},
    )


@login_required
@require_POST
def ajukan_booking_web(request, kamar_id):
    kamar = get_object_or_404(Kamar, pk=kamar_id)
    if kamar.status != Kamar.Status.KOSONG:
        messages.error(request, "Kamar sudah terisi.")
        return redirect("detail_kamar", kamar_id=kamar.id)

    nama = request.POST.get("nama", "").strip()
    no_hp = request.POST.get("no_hp", "").strip()
    tanggal_raw = request.POST.get("tanggal_survai", "").strip()
    catatan = request.POST.get("catatan", "").strip()

    if not nama or not no_hp or not tanggal_raw:
        messages.error(
            request, "Nama, nomor HP, dan jadwal survei wajib diisi."
        )
        return redirect("detail_kamar", kamar_id=kamar.id)

    try:
        dt_survai = datetime.fromisoformat(tanggal_raw)
    except ValueError:
        messages.error(request, "Format jadwal survei tidak valid.")
        return redirect("detail_kamar", kamar_id=kamar.id)

    if timezone.is_naive(dt_survai):
        dt_survai = timezone.make_aware(dt_survai)

    BookingSurvei.objects.create(
        kamar=kamar,
        dibuat_oleh=request.user,
        nama=nama,
        no_hp=no_hp,
        tanggal_survai=dt_survai,
        catatan=catatan,
    )
    messages.success(
        request,
        f"Permintaan survei Kamar {kamar.nomor} berhasil diajukan. "
        "Pengelola akan mengonfirmasi maksimal dalam 24 jam.",
    )
    return redirect("booking_page")


@login_required
def booking_page(request):
    user = request.user
    pengelola = is_pengelola(user)
    if pengelola:
        daftar = BookingSurvei.objects.select_related(
            "kamar", "dibuat_oleh"
        ).all()
    else:
        daftar = BookingSurvei.objects.select_related(
            "kamar", "dibuat_oleh"
        ).filter(dibuat_oleh=user)
    return render(
        request,
        "booking.html",
        {
            "booking_list": daftar,
            "is_pengelola_user": pengelola,
        },
    )


@login_required
@require_POST
def konfirmasi_booking_web(request, booking_id):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    booking = get_object_or_404(BookingSurvei, pk=booking_id)
    if booking.status != BookingSurvei.Status.MENUNGGU:
        messages.error(request, "Booking sudah diproses.")
        return redirect("booking_page")
    if not booking.masih_bisa_dikonfirmasi():
        messages.error(request, "Batas konfirmasi 24 jam sudah lewat.")
        return redirect("booking_page")
    booking.status = BookingSurvei.Status.DIKONFIRMASI
    booking.dikonfirmasi_pada = timezone.now()
    booking.save(update_fields=["status", "dikonfirmasi_pada"])
    messages.success(
        request,
        f"Booking survei Kamar {booking.kamar.nomor} untuk {booking.nama} "
        "berhasil dikonfirmasi.",
    )
    return redirect("booking_page")


@login_required
@require_POST
def tolak_booking_web(request, booking_id):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)
    booking = get_object_or_404(BookingSurvei, pk=booking_id)
    if booking.status != BookingSurvei.Status.MENUNGGU:
        messages.error(request, "Booking sudah diproses.")
        return redirect("booking_page")
    booking.status = BookingSurvei.Status.DITOLAK
    booking.save(update_fields=["status"])
    messages.success(
        request,
        f"Booking survei Kamar {booking.kamar.nomor} untuk {booking.nama} "
        "telah ditolak.",
    )
    return redirect("booking_page")
