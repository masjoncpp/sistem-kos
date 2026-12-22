"""Test rekap laporan: JSON, PDF, dan CSV."""

from django.test import TestCase

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    buat_tagihan,
)


class LaporanTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )
        buat_hunian(self.budi, self.kamar)
        buat_tagihan(
            self.budi, self.kamar, periode="2026-11", status="Lunas"
        )
        buat_tagihan(self.budi, self.kamar, periode="2026-12")

    def test_dashboard_pemilik_200(self):
        self.client.force_login(self.pemilik)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kost Bapak Sugiono")

    def test_dashboard_penghuni_403(self):
        self.client.force_login(self.budi)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_rekap_pdf_pemilik_200(self):
        self.client.force_login(self.pemilik)
        response = self.client.get("/laporan/rekap.pdf")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_rekap_csv_pemilik_200(self):
        self.client.force_login(self.pemilik)
        response = self.client.get("/laporan/rekap.csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("Kost Bapak Sugiono", response.content.decode())

    def test_rekap_json_pemilik_200(self):
        self.client.force_login(self.pemilik)
        response = self.client.get("/api/laporan/rekap/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_kamar"], 1)
        self.assertEqual(response.json()["pemasukan"], 550000)

    def test_rekap_json_penghuni_403(self):
        self.client.force_login(self.budi)
        response = self.client.get("/api/laporan/rekap/")
        self.assertEqual(response.status_code, 403)
