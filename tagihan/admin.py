from django.contrib import admin

from tagihan.models import (
    JadwalPengingat,
    Notifikasi,
    ParameterSistem,
    Tagihan,
    TransaksiPembayaran,
)


@admin.register(Tagihan)
class TagihanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "penghuni",
        "kamar",
        "periode",
        "jumlah",
        "jatuh_tempo",
        "status",
    )
    list_filter = ("status", "periode")


@admin.register(TransaksiPembayaran)
class TransaksiPembayaranAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order_id",
        "tagihan",
        "metode",
        "jumlah",
        "status",
    )
    list_filter = ("metode", "status")


@admin.register(Notifikasi)
class NotifikasiAdmin(admin.ModelAdmin):
    list_display = ("id", "penerima", "judul", "jenis", "dibaca")
    list_filter = ("jenis", "dibaca")


@admin.register(JadwalPengingat)
class JadwalPengingatAdmin(admin.ModelAdmin):
    list_display = ("id", "tagihan", "jenis", "dijadwalkan_pada", "terkirim")
    list_filter = ("jenis", "terkirim")


@admin.register(ParameterSistem)
class ParameterSistemAdmin(admin.ModelAdmin):
    list_display = ("kunci", "nilai", "keterangan")
