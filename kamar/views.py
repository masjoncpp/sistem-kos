"""Halaman web katalog, detail kamar, dan booking survei."""

import re
from datetime import datetime
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import is_pengelola
from kamar.models import BookingSurvei, Kamar
from tagihan.models import ParameterSistem


def _parse_int(nilai):
    if not nilai:
        return None
    try:
        return int(str(nilai).strip())
    except ValueError:
        return None


def _normalisasi_nomor_whatsapp(nomor):
    """Ubah nomor telepon Indonesia ke format digit wa.me (62...)."""
    digit = re.sub(r"\D", "", str(nomor or ""))
    if not digit:
        return ""
    if digit.startswith("0"):
        digit = "62" + digit[1:]
    elif digit.startswith("8"):
        digit = "62" + digit
    if len(digit) < 9:
        return ""
    return digit


def _ambil_nomor_whatsapp():
    """Ambil nomor WhatsApp dari ParameterSistem atau env WHATSAPP_NUMBER."""
    param = (
        ParameterSistem.objects.filter(kunci="NOMOR_WHATSAPP")
        .values_list("nilai", flat=True)
        .first()
    )
    if param and param.strip():
        return _normalisasi_nomor_whatsapp(param)
    return _normalisasi_nomor_whatsapp(
        getattr(settings, "WHATSAPP_NUMBER", "")
    )


def _format_rupiah(angka):
    return f"Rp{int(angka or 0):,}".replace(",", ".")


def _buat_pesan_whatsapp(kamar=None, tarif_bulanan=550000):
    if kamar:
        return (
            f"Halo, saya ingin menanyakan ketersediaan dan jadwal survei "
            f"Kamar {kamar.nomor} di Kost Bapak Sugiono, Kota Semarang "
            f"({_format_rupiah(kamar.harga_bulanan)}/bulan)."
        )
    return (
        "Halo, saya ingin menanyakan kamar kosong dan jadwal survei "
        f"di Kost Bapak Sugiono, Kota Semarang "
        f"({_format_rupiah(tarif_bulanan)}/bulan)."
    )


def katalog(request):
    semua_kamar = list(Kamar.objects.all())
    total_kamar = len(semua_kamar)
    kamar_kosong = [
        k for k in semua_kamar if k.status == Kamar.Status.KOSONG
    ]
    kamar_terisi = [
        k for k in semua_kamar if k.status == Kamar.Status.TERISI
    ]
    kamar_unggulan = (
        kamar_kosong[0]
        if kamar_kosong
        else (semua_kamar[0] if semua_kamar else None)
    )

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

    tarif_param = (
        ParameterSistem.objects.filter(kunci="TARIF_BULANAN")
        .values_list("nilai", flat=True)
        .first()
    )
    tarif_bulanan = _parse_int(tarif_param) or (
        kamar_unggulan.harga_bulanan if kamar_unggulan else 550000
    )
    bayar_awal_tiga_bulan = tarif_bulanan * 3

    whatsapp_number = _ambil_nomor_whatsapp()
    whatsapp_default_message = _buat_pesan_whatsapp(
        kamar_unggulan if kamar_unggulan and kamar_unggulan.status == Kamar.Status.KOSONG else None,
        tarif_bulanan,
    )
    whatsapp_default_url = (
        f"https://wa.me/{whatsapp_number}?text={quote(whatsapp_default_message)}"
        if whatsapp_number
        else ""
    )

    url_name = (
        request.resolver_match.url_name
        if request.resolver_match
        else ""
    )
    template_name = (
        "landing.html"
        if url_name == "katalog" and not filter_aktif
        else "katalog.html"
    )

    kamar_data = [
        {
            "id": kamar.id,
            "nomor": kamar.nomor,
            "tipe": kamar.tipe,
            "harga_bulanan": kamar.harga_bulanan,
            "status": kamar.status,
            "deskripsi": kamar.deskripsi,
            "fasilitas": kamar.daftar_fasilitas(),
            "detail_url": reverse("detail_kamar", args=[kamar.id]),
            "foto_url": kamar.foto.url if kamar.foto else "",
        }
        for kamar in hasil
    ]
    meta_data = {
        "whatsappNumber": whatsapp_number,
        "tarifBulanan": tarif_bulanan,
    }

    return render(
        request,
        template_name,
        {
            "kamar_list": hasil,
            "total_kamar": total_kamar,
            "jumlah_kosong": len(kamar_kosong),
            "jumlah_terisi": len(kamar_terisi),
            "kamar_kosong_list": kamar_kosong,
            "kamar_unggulan": kamar_unggulan,
            "opsi_fasilitas": opsi_fasilitas,
            "tarif_bulanan": tarif_bulanan,
            "bayar_awal_tiga_bulan": bayar_awal_tiga_bulan,
            "whatsapp_number": whatsapp_number,
            "whatsapp_ready": bool(whatsapp_number),
            "whatsapp_default_message": whatsapp_default_message,
            "whatsapp_default_url": whatsapp_default_url,
            "kamar_data": kamar_data,
            "meta_data": meta_data,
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
