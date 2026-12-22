from django.contrib import admin

from tiket.models import (
    CatatanLogInsiden,
    DetailBarangHilang,
    LogInsidenKehilangan,
    SLATiket,
    TiketKomplain,
    TindakLanjut,
)


@admin.register(SLATiket)
class SLATiketAdmin(admin.ModelAdmin):
    list_display = ("prioritas", "respons_jam", "selesai_jam")


@admin.register(TiketKomplain)
class TiketKomplainAdmin(admin.ModelAdmin):
    list_display = (
        "nomor",
        "penghuni",
        "kamar",
        "judul",
        "prioritas",
        "status",
        "sla_deadline",
    )
    list_filter = ("prioritas", "status")


@admin.register(TindakLanjut)
class TindakLanjutAdmin(admin.ModelAdmin):
    list_display = ("id", "tiket", "penulis", "created_at")


@admin.register(LogInsidenKehilangan)
class LogInsidenKehilanganAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "pelapor",
        "kamar",
        "judul",
        "status",
        "tanggal_kejadian",
    )
    list_filter = ("status",)

    def has_delete_permission(self, request, obj=None):
        # BR-05: log insiden hanya boleh ditambah, tidak boleh dihapus.
        return False


@admin.register(CatatanLogInsiden)
class CatatanLogInsidenAdmin(admin.ModelAdmin):
    list_display = ("id", "log", "penulis", "created_at")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DetailBarangHilang)
class DetailBarangHilangAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "log",
        "nama_barang",
        "perkiraan_nilai",
    )

    def has_delete_permission(self, request, obj=None):
        return False
