"""Halaman web katalog dan detail kamar (publik)."""

from django.shortcuts import get_object_or_404, render

from kamar.models import Kamar


def katalog(request):
    kamar_list = Kamar.objects.all()
    return render(
        request, "katalog.html", {"kamar_list": kamar_list}
    )


def detail_kamar(request, kamar_id):
    kamar = get_object_or_404(Kamar, pk=kamar_id)
    return render(request, "detail_kamar.html", {"kamar": kamar})
