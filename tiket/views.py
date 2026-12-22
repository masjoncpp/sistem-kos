"""Halaman web daftar tiket (butuh login)."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.permissions import is_pengelola
from tiket.models import TiketKomplain


@login_required
def tiket_page(request):
    user = request.user
    if is_pengelola(user):
        daftar = TiketKomplain.objects.select_related(
            "penghuni", "kamar"
        ).all()
    else:
        daftar = TiketKomplain.objects.select_related(
            "penghuni", "kamar"
        ).filter(penghuni=user)
    return render(request, "tiket.html", {"tiket_list": daftar})
