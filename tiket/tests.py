"""Test tiket komplain: hanya penghuni aktif boleh membuat."""

import json

from django.test import TestCase

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    header_token,
)
from tiket.models import (
    CatatanLogInsiden,
    DetailBarangHilang,
    LogInsidenKehilangan,
    TiketKomplain,
)


class TiketTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.ani = buat_pengguna("ani", "ani123", "PENGHUNI")
        self.penjaga = buat_pengguna(
            "penjaga", "penjaga123", "PENJAGA"
        )
        buat_hunian(self.budi, self.kamar)

    def _buat_body(self):
        return json.dumps(
            {
                "judul": "Keran bocor",
                "deskripsi": "Keran kamar mandi menetes terus.",
                "prioritas": "Tinggi",
            }
        )

    def test_buat_tiket_penghuni_aktif_201(self):
        response = self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["status"], "Open")
        self.assertEqual(data["prioritas"], "Tinggi")
        self.assertTrue(data["nomor"].startswith("TKT-"))
        self.assertIsNotNone(data["sla_deadline"])
        tiket = TiketKomplain.objects.get(pk=data["id"])
        self.assertEqual(tiket.sla_respons_jam, 2)
        self.assertEqual(tiket.sla_selesai_jam, 24)

    def test_buat_tiket_bukan_penghuni_aktif_403(self):
        response = self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
            **header_token(self.ani),
        )
        self.assertEqual(response.status_code, 403)

    def test_buat_tiket_tanpa_token_401(self):
        response = self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_penghuni_hanya_melihat_tiket_sendiri(self):
        self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
            **header_token(self.budi),
        )
        response = self.client.get(
            "/api/tiket/", **header_token(self.ani)
        )
        self.assertEqual(len(response.json()), 0)
        response = self.client.get(
            "/api/tiket/", **header_token(self.penjaga)
        )
        self.assertEqual(len(response.json()), 1)

    def test_ubah_status_oleh_penjaga_200(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu mati",
            deskripsi="Lampu kamar mati.",
            prioritas="Sedang",
        )
        response = self.client.patch(
            f"/api/tiket/{tiket.pk}",
            json.dumps({"status": "In Progress"}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "In Progress")

    def test_ubah_status_oleh_penghuni_403(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu mati",
            deskripsi="Lampu kamar mati.",
            prioritas="Sedang",
        )
        response = self.client.patch(
            f"/api/tiket/{tiket.pk}",
            json.dumps({"status": "Closed"}),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 403)

    def test_tindak_lanjut_oleh_penjaga_201(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu mati",
            deskripsi="Lampu kamar mati.",
            prioritas="Sedang",
        )
        response = self.client.post(
            f"/api/tiket/{tiket.pk}/tindak-lanjut",
            json.dumps({"pesan": "Teknisi dijadwalkan besok."}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["tiket_nomor"], tiket.nomor)

    def test_tindak_lanjut_oleh_penghuni_403(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu mati",
            deskripsi="Lampu kamar mati.",
            prioritas="Sedang",
        )
        response = self.client.post(
            f"/api/tiket/{tiket.pk}/tindak-lanjut",
            json.dumps({"pesan": "Tolong cepat."}),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 403)


class LogInsidenTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")

    def test_log_insiden_bisa_dibuat_dan_dibaca(self):
        from datetime import date

        log = LogInsidenKehilangan.objects.create(
            pelapor=self.budi,
            kamar=self.kamar,
            judul="Dompet hilang",
            deskripsi="Dompet tertinggal di ruang cuci.",
            tanggal_kejadian=date(2026, 12, 20),
        )
        CatatanLogInsiden.objects.create(
            log=log,
            penulis=self.budi,
            catatan="Sudah dicek ke penjaga.",
        )
        DetailBarangHilang.objects.create(
            log=log,
            nama_barang="Dompet kulit coklat",
            ciri="Berisi KTP dan uang tunai",
            perkiraan_nilai=500000,
        )
        self.assertEqual(log.status, "Dilaporkan")
        self.assertEqual(log.catatan.count(), 1)
        self.assertEqual(log.barang_hilang.count(), 1)
        self.assertEqual(
            log.barang_hilang.first().nama_barang,
            "Dompet kulit coklat",
        )
