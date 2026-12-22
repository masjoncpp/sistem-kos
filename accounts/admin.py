from django.contrib import admin

from accounts.models import Pengguna


@admin.register(Pengguna)
class PenggunaAdmin(admin.ModelAdmin):
    list_display = ("id", "username", "role", "no_hp", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("username", "no_hp")
