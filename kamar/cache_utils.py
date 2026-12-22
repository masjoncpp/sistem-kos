"""Cache katalog kamar, mengikuti pola Modul 9 LAB E.

Kunci cache memakai nama logis tanpa awalan, karena awalan
"kos" sudah ditambahkan otomatis oleh KEY_PREFIX di settings.
Kunci Redis yang sebenarnya menjadi kos:1:daftar:kamar dan
kos:1:detail:kamar:{id}. Penghapusan didaftarkan lewat
transaction.on_commit agar hanya berjalan sesudah transaksi
database berhasil.
"""

from django.core.cache import cache
from django.db import transaction

DAFTAR_KAMAR_KEY = "daftar:kamar"
DETAIL_KAMAR_KEY = "detail:kamar:{kamar_id}"
TTL_DAFTAR_KAMAR = 300
TTL_DETAIL_KAMAR = 300


def invalidate_kamar_cache(kamar_id=None):
    keys = [DAFTAR_KAMAR_KEY]
    if kamar_id is not None:
        keys.append(DETAIL_KAMAR_KEY.format(kamar_id=kamar_id))
    transaction.on_commit(lambda: cache.delete_many(keys))
