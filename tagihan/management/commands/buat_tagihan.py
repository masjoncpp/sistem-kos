from django.core.management.base import BaseCommand

from tagihan.services import buat_tagihan_periode_berikut


class Command(BaseCommand):
    help = "Buat tagihan periode berikut untuk semua hunian aktif"

    def handle(self, *args, **options):
        dibuat = buat_tagihan_periode_berikut()
        self.stdout.write(
            self.style.SUCCESS(f"{dibuat} tagihan baru dibuat.")
        )
