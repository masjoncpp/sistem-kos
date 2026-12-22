from django.contrib import admin

from kamar.models import BookingSurvei, Hunian, Kamar


@admin.register(Kamar)
class KamarAdmin(admin.ModelAdmin):
    list_display = ("id", "nomor", "tipe", "harga_bulanan", "status")
    list_filter = ("status", "tipe")
    search_fields = ("nomor",)


@admin.register(Hunian)
class HunianAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "penghuni",
        "kamar",
        "tanggal_masuk",
        "tanggal_berakhir",
        "aktif",
    )
    list_filter = ("aktif",)


@admin.register(BookingSurvei)
class BookingSurveiAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nama",
        "kamar",
        "tanggal_survai",
        "status",
        "created_at",
    )
    list_filter = ("status",)
