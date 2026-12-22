from django.core.management.base import BaseCommand

from tagihan.services import (
    buat_pengingat_jatuh_tempo,
    tandai_tagihan_terlambat,
)


class Command(BaseCommand):
    help = "Kirim pengingat jatuh tempo dan tandai tagihan terlambat"

    def handle(self, *args, **options):
        terkirim = buat_pengingat_jatuh_tempo()
        terlambat = tandai_tagihan_terlambat()
        self.stdout.write(
            self.style.SUCCESS(
                f"{terkirim} pengingat terkirim, "
                f"{terlambat} tagihan jadi Terlambat."
            )
        )
