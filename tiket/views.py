"""Halaman web tiket aduan, tindak lanjut, dan perubahan status (BR-03)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.permissions import hunian_aktif, is_pengelola
from tagihan.models import Notifikasi
from tiket.models import (
    TRANSISI_STATUS_DIIZINKAN,
    TiketKomplain,
    TindakLanjut,
    beritahu_pengelola_tiket_baru,
)


@login_required
def tiket_page(request):
    user = request.user
    pengelola = is_pengelola(user)
    if pengelola:
        daftar = (
            TiketKomplain.objects.select_related("penghuni", "kamar")
            .prefetch_related("tindak_lanjut__penulis")
            .all()
        )
    else:
        daftar = (
            TiketKomplain.objects.select_related("penghuni", "kamar")
            .prefetch_related("tindak_lanjut__penulis")
            .filter(penghuni=user)
        )

    notifikasi_tiket_list = Notifikasi.objects.filter(
        penerima=user, jenis=Notifikasi.Jenis.TIKET
    ).order_by("-created_at")[:10]

    return render(
        request,
        "tiket.html",
        {
            "tiket_list": daftar,
            "is_pengelola_user": pengelola,
            "hunian_user": hunian_aktif(user),
            "notifikasi_tiket_list": notifikasi_tiket_list,
        },
    )


@login_required
@require_POST
def buat_tiket_web(request):
    hunian = hunian_aktif(request.user)
    if hunian is None:
        return render(request, "403.html", status=403)

    judul = request.POST.get("judul", "").strip()
    deskripsi = request.POST.get("deskripsi", "").strip()
    prioritas = request.POST.get("prioritas", "Sedang").strip()

    if not judul or not deskripsi:
        messages.error(request, "Judul dan deskripsi keluhan wajib diisi.")
        return redirect("tiket_page")
    if prioritas not in ("Tinggi", "Sedang", "Rendah"):
        messages.error(request, "Prioritas tiket tidak dikenal.")
        return redirect("tiket_page")

    tiket = TiketKomplain.objects.create(
        penghuni=request.user,
        kamar=hunian.kamar,
        hunian=hunian,
        judul=judul,
        deskripsi=deskripsi,
        prioritas=prioritas,
    )
    beritahu_pengelola_tiket_baru(tiket)
    messages.success(
        request,
        f"Tiket {tiket.nomor} ({tiket.prioritas}) berhasil dibuat dengan "
        f"SLA respons {tiket.sla_respons_jam} jam dan selesai "
        f"{tiket.sla_selesai_jam} jam.",
    )
    return redirect("tiket_page")


@login_required
@require_POST
def ubah_status_tiket_web(request, tiket_id):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)

    tiket = get_object_or_404(TiketKomplain, pk=tiket_id)
    status_baru = request.POST.get("status", "").strip()
    if status_baru not in ("Open", "In Progress", "Closed"):
        messages.error(request, "Status tiket tidak dikenal.")
        return redirect("tiket_page")
    if status_baru not in TRANSISI_STATUS_DIIZINKAN.get(tiket.status, ()):
        messages.error(
            request,
            f"Transisi status dari {tiket.status} ke {status_baru} tidak diizinkan.",
        )
        return redirect("tiket_page")

    tiket.status = status_baru
    tiket.ditutup_pada = (
        timezone.now() if status_baru == "Closed" else None
    )
    tiket.save(update_fields=["status", "ditutup_pada"])
    Notifikasi.objects.create(
        penerima=tiket.penghuni,
        judul=f"Status tiket {tiket.nomor} menjadi {tiket.status}",
        pesan=f"Tiket '{tiket.judul}' kini berstatus {tiket.status}.",
        jenis=Notifikasi.Jenis.TIKET,
    )
    messages.success(
        request,
        f"Status tiket {tiket.nomor} berhasil diubah menjadi {tiket.status}.",
    )
    return redirect("tiket_page")


@login_required
@require_POST
def tambah_tindak_lanjut_web(request, tiket_id):
    if not is_pengelola(request.user):
        return render(request, "403.html", status=403)

    tiket = get_object_or_404(TiketKomplain, pk=tiket_id)
    if tiket.status == TiketKomplain.Status.CLOSED:
        messages.error(
            request,
            "Tiket sudah Closed dan tidak dapat ditambah tindak lanjut.",
        )
        return redirect("tiket_page")
    pesan = request.POST.get("pesan", "").strip()
    if not pesan:
        messages.error(request, "Catatan tindak lanjut wajib diisi.")
        return redirect("tiket_page")

    lanjut = TindakLanjut.objects.create(
        tiket=tiket, penulis=request.user, pesan=pesan
    )
    Notifikasi.objects.create(
        penerima=tiket.penghuni,
        judul=f"Tindak lanjut tiket {tiket.nomor}",
        pesan=lanjut.pesan,
        jenis=Notifikasi.Jenis.TIKET,
    )
    messages.success(
        request,
        f"Tindak lanjut untuk tiket {tiket.nomor} berhasil ditambahkan.",
    )
    return redirect("tiket_page")
