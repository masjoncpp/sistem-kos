"""URL utama proyek Sistem Informasi Pengelolaan Rumah Kos.

Halaman web memakai session auth Django, sedangkan data
program memakai REST API Django Ninja di bawah /api/.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from kamar.api import api as kos_api
from kamar.views import (
    ajukan_booking_web,
    booking_page,
    detail_kamar,
    katalog,
    konfirmasi_booking_web,
    tolak_booking_web,
)
from laporan.views import (
    dashboard_pemilik,
    rekap_bulanan,
    rekap_csv,
    rekap_json,
    rekap_pdf,
)
from tagihan.views import (
    bayar_manual_web,
    mulai_simulator_web,
    simulator_bayar,
    tagihan_page,
    verifikasi_manual_web,
)
from tiket.views import (
    buat_tiket_web,
    tambah_tindak_lanjut_web,
    tiket_page,
    ubah_status_tiket_web,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", kos_api.urls),
    path("", katalog, name="katalog"),
    path("katalog/", katalog, name="katalog_alias"),
    path("kamar/<int:kamar_id>/", detail_kamar, name="detail_kamar"),
    path(
        "kamar/<int:kamar_id>/booking/",
        ajukan_booking_web,
        name="ajukan_booking_web",
    ),
    path("booking/", booking_page, name="booking_page"),
    path(
        "booking/<int:booking_id>/konfirmasi/",
        konfirmasi_booking_web,
        name="konfirmasi_booking_web",
    ),
    path(
        "booking/<int:booking_id>/tolak/",
        tolak_booking_web,
        name="tolak_booking_web",
    ),
    path("dashboard/", dashboard_pemilik, name="dashboard_pemilik"),
    path("tagihan/", tagihan_page, name="tagihan_page"),
    path(
        "tagihan/<int:tagihan_id>/bayar-manual/",
        bayar_manual_web,
        name="bayar_manual_web",
    ),
    path(
        "tagihan/<int:tagihan_id>/simulator/",
        mulai_simulator_web,
        name="mulai_simulator_web",
    ),
    path(
        "tagihan/transaksi/<int:transaksi_id>/verifikasi/",
        verifikasi_manual_web,
        name="verifikasi_manual_web",
    ),
    path("tiket/", tiket_page, name="tiket_page"),
    path("tiket/buat/", buat_tiket_web, name="buat_tiket_web"),
    path(
        "tiket/<int:tiket_id>/status/",
        ubah_status_tiket_web,
        name="ubah_status_tiket_web",
    ),
    path(
        "tiket/<int:tiket_id>/tindak-lanjut/",
        tambah_tindak_lanjut_web,
        name="tambah_tindak_lanjut_web",
    ),
    path(
        "simulator/bayar/<str:order_id>/",
        simulator_bayar,
        name="simulator_bayar",
    ),
    path("laporan/rekap/", rekap_bulanan, name="rekap_bulanan"),
    path("laporan/rekap.pdf", rekap_pdf, name="rekap_pdf"),
    path("laporan/rekap.csv", rekap_csv, name="rekap_csv"),
    path("api/laporan/rekap/", rekap_json, name="rekap_json"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
]

if settings.DEBUG:
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
    )
