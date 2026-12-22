"""Test rekap bulanan, dashboard final pemilik, PDF, CSV, dan JSON."""

import json
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    buat_tagihan,
)
from laporan.templatetags.format_id import format_persen, format_rupiah
from tagihan.models import Notifikasi, Tagihan, TransaksiPembayaran
from tiket.models import TiketKomplain


class LaporanTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01", status="Terisi")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )
        self.penjaga = buat_pengguna(
            "penjaga", "penjaga123", "PENJAGA"
        )
        buat_hunian(self.budi, self.kamar)
        self.tagihan_lunas = buat_tagihan(
            self.budi, self.kamar, periode="2026-11", status="Lunas"
        )
        self.tagihan_menunggu = buat_tagihan(
            self.budi, self.kamar, periode="2026-12"
        )

    def test_dashboard_pemilik_200(self):
        self.client.force_login(self.pemilik)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kost Bapak Sugiono")

    def test_dashboard_penjaga_200(self):
        self.client.force_login(self.penjaga)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)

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

    def test_rekap_pdf_penjaga_200_dan_penghuni_403(self):
        self.client.force_login(self.penjaga)
        response_penjaga = self.client.get("/laporan/rekap.pdf")
        self.assertEqual(response_penjaga.status_code, 200)
        self.assertEqual(
            response_penjaga["Content-Type"], "application/pdf"
        )

        self.client.force_login(self.budi)
        response_budi = self.client.get("/laporan/rekap.pdf")
        self.assertEqual(response_budi.status_code, 403)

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

    def test_rekap_bulanan_akses_rbac(self):
        response_anon = self.client.get("/laporan/rekap/")
        self.assertEqual(response_anon.status_code, 302)

        self.client.force_login(self.budi)
        response_budi = self.client.get("/laporan/rekap/")
        self.assertEqual(response_budi.status_code, 403)

        self.client.force_login(self.penjaga)
        response_penjaga = self.client.get("/laporan/rekap/")
        self.assertEqual(response_penjaga.status_code, 200)

        self.client.force_login(self.pemilik)
        response_pemilik = self.client.get("/laporan/rekap/")
        self.assertEqual(response_pemilik.status_code, 200)
        self.assertContains(response_pemilik, "Rekap Bulanan")

    def _siapkan_skenario_rekap_lengkap(self):
        """Siapkan 4 kamar (50% terisi), 6 tagihan di 2026-11, dan 4 tiket."""
        kamar_02 = buat_kamar("02", status="Terisi")
        buat_kamar("03", status="Kosong")
        kamar_04 = buat_kamar("04", status="Kosong")

        andi = buat_pengguna("andi", "andi123", "PENGHUNI")
        citra = buat_pengguna("citra", "citra123", "PENGHUNI")
        dewi = buat_pengguna("dewi", "dewi123", "PENGHUNI")
        eka = buat_pengguna("eka", "eka123", "PENGHUNI")
        buat_hunian(andi, kamar_02)

        # Tagihan 2026-11: 3 Lunas (2 manual: transfer & QRIS, 1 simulator)
        TransaksiPembayaran.objects.create(
            order_id="KOS-MANUAL01",
            tagihan=self.tagihan_lunas,
            metode=TransaksiPembayaran.Metode.MANUAL_TRANSFER,
            jumlah=550000,
            status=TransaksiPembayaran.Status.LUNAS,
        )
        t_qris = buat_tagihan(
            andi, kamar_02, periode="2026-11", status="Lunas"
        )
        TransaksiPembayaran.objects.create(
            order_id="KOS-MANUAL02",
            tagihan=t_qris,
            metode=TransaksiPembayaran.Metode.MANUAL_QRIS,
            jumlah=550000,
            status=TransaksiPembayaran.Status.LUNAS,
        )
        t_sim = buat_tagihan(
            citra, kamar_04, periode="2026-11", status="Lunas"
        )
        TransaksiPembayaran.objects.create(
            order_id="KOS-SIM00001",
            tagihan=t_sim,
            metode=TransaksiPembayaran.Metode.SIMULATOR,
            jumlah=550000,
            status=TransaksiPembayaran.Status.LUNAS,
        )

        # Tagihan 2026-11 non-lunas: 1 Menunggu, 1 Menunggu Verifikasi, 1 Terlambat
        buat_tagihan(dewi, kamar_04, periode="2026-11", status="Menunggu")
        buat_tagihan(
            eka,
            kamar_04,
            periode="2026-11",
            status=Tagihan.Status.MENUNGGU_VERIFIKASI,
        )
        buat_tagihan(
            andi, kamar_04, periode="2026-11", status="Terlambat"
        )

        # Tagihan periode lain (2026-10) yang tidak boleh ikut hitungan 2026-11
        t_okt = buat_tagihan(
            self.budi, self.kamar, periode="2026-10", status="Lunas"
        )
        TransaksiPembayaran.objects.create(
            order_id="KOS-OKT00001",
            tagihan=t_okt,
            metode=TransaksiPembayaran.Metode.SIMULATOR,
            jumlah=550000,
            status=TransaksiPembayaran.Status.LUNAS,
        )

        # Tiket: 2 Open (1 lewat SLA), 1 In Progress (lewat SLA), 1 Closed (deadline lewat, bukan lewat SLA)
        sekarang = timezone.now()
        TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu redup",
            deskripsi="Lampu kamar berkedip.",
            prioritas="Rendah",
            status="Open",
        )
        tiket_open_telat = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Keran bocor",
            deskripsi="Air terus menetes.",
            prioritas="Tinggi",
            status="Open",
        )
        TiketKomplain.objects.filter(pk=tiket_open_telat.pk).update(
            sla_deadline=sekarang - timedelta(hours=3)
        )
        tiket_prog_telat = TiketKomplain.objects.create(
            penghuni=andi,
            kamar=kamar_02,
            judul="WiFi putus",
            deskripsi="Koneksi lambat di kamar 02.",
            prioritas="Sedang",
            status="In Progress",
        )
        TiketKomplain.objects.filter(pk=tiket_prog_telat.pk).update(
            sla_deadline=sekarang - timedelta(hours=1)
        )
        tiket_closed = TiketKomplain.objects.create(
            penghuni=andi,
            kamar=kamar_02,
            judul="Kunci seret",
            deskripsi="Sudah diperbaiki.",
            prioritas="Rendah",
            status="Closed",
            ditutup_pada=sekarang,
        )
        TiketKomplain.objects.filter(pk=tiket_closed.pk).update(
            sla_deadline=sekarang - timedelta(hours=5)
        )

    def test_rekap_bulanan_angka_dan_filter_periode(self):
        self._siapkan_skenario_rekap_lengkap()
        self.client.force_login(self.pemilik)

        resp_json = self.client.get("/api/laporan/rekap/?periode=2026-11")
        self.assertEqual(resp_json.status_code, 200)
        data = resp_json.json()
        self.assertEqual(data["periode"], "2026-11")
        self.assertEqual(data["pemasukan"], 1650000)
        self.assertEqual(data["pemasukan_manual"], 1100000)
        self.assertEqual(data["transaksi_manual_lunas"], 2)
        self.assertEqual(data["pemasukan_simulator"], 550000)
        self.assertEqual(data["transaksi_simulator_lunas"], 1)
        self.assertEqual(data["tagihan_per_status"]["Lunas"], 3)
        self.assertEqual(data["tagihan_per_status"]["Menunggu"], 1)
        self.assertEqual(
            data["tagihan_per_status"]["Menunggu Verifikasi"], 1
        )
        self.assertEqual(data["tagihan_per_status"]["Terlambat"], 1)
        self.assertEqual(data["total_kamar"], 4)
        self.assertEqual(data["kamar_terisi"], 2)
        self.assertEqual(data["kamar_kosong"], 2)
        self.assertEqual(data["okupansi_persen"], 50.0)
        self.assertEqual(data["kosong_persen"], 50.0)
        self.assertEqual(data["tiket_per_status"]["Open"], 2)
        self.assertEqual(data["tiket_per_status"]["In Progress"], 1)
        self.assertEqual(data["tiket_per_status"]["Closed"], 1)
        self.assertEqual(data["tiket_lewat_sla"], 2)

        resp_html = self.client.get("/laporan/rekap/?periode=2026-11")
        self.assertEqual(resp_html.status_code, 200)
        self.assertContains(resp_html, "Rp1.650.000")
        self.assertContains(resp_html, "Rp1.100.000")
        self.assertContains(resp_html, "Rp550.000")
        self.assertContains(resp_html, "50%")
        self.assertContains(resp_html, "Lewat SLA")
        self.assertContains(resp_html, "/laporan/rekap.pdf?periode=2026-11")

    def test_rekap_pdf_isi_sinkron_dengan_halaman_rekap(self):
        self._siapkan_skenario_rekap_lengkap()
        self.client.force_login(self.pemilik)

        resp_pdf = self.client.get("/laporan/rekap.pdf?periode=2026-11")
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf["Content-Type"], "application/pdf")
        self.assertIn(
            "rekap-kos-2026-11.pdf", resp_pdf["Content-Disposition"]
        )
        self.assertTrue(resp_pdf.content.startswith(b"%PDF"))

        isi_pdf = (
            resp_pdf.content.decode("latin-1")
            .replace(r"\(", "(")
            .replace(r"\)", ")")
        )
        for teks in [
            "Periode: 2026-11",
            "Total Pemasukan Lunas: Rp1.650.000",
            "Metode Manual (Transfer Bank / QRIS): Rp1.100.000 (2 tagihan)",
            "Metode Simulator Gateway: Rp550.000 (1 tagihan)",
            "Lunas: 3",
            "Menunggu: 1",
            "Menunggu Verifikasi: 1",
            "Terlambat: 1",
            "Kamar Terisi: 2 kamar (50%)",
            "Kamar Kosong: 2 kamar (50%)",
            "Open: 2",
            "In Progress: 1",
            "Closed: 1",
            "Lewat SLA: 2",
        ]:
            self.assertIn(teks, isi_pdf)

    def test_dashboard_final_memuat_kpi_grafik_dan_daftar_terbaru(self):
        periode_ini = timezone.localdate().strftime("%Y-%m")
        kamar_02 = buat_kamar("02", status="Kosong")
        t_bulan_ini = buat_tagihan(
            self.budi, kamar_02, periode=periode_ini, status="Lunas"
        )
        TransaksiPembayaran.objects.create(
            order_id="KOS-BLNINI01",
            tagihan=t_bulan_ini,
            metode=TransaksiPembayaran.Metode.MANUAL_TRANSFER,
            jumlah=550000,
            status=TransaksiPembayaran.Status.LUNAS,
        )
        TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Pintu berbunyi",
            deskripsi="Engsel pintu perlu pelumas.",
            prioritas="Sedang",
            status="Open",
        )
        Notifikasi.objects.create(
            penerima=self.pemilik,
            judul="Tiket baru TKT-0001",
            pesan="Tiket Pintu berbunyi menunggu penanganan.",
            jenis=Notifikasi.Jenis.TIKET,
        )

        self.client.force_login(self.pemilik)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["rekap"]["pemasukan_bulan_berjalan"], 550000
        )
        okupansi_json = json.loads(response.context["grafik_okupansi"])
        self.assertEqual(okupansi_json, {"terisi": 1, "kosong": 1})
        self.assertContains(response, "Pemasukan Bulan Ini")
        self.assertContains(response, "grafik-pemasukan")
        self.assertContains(response, "grafik-okupansi")
        self.assertContains(response, "Tagihan Terbaru")
        self.assertContains(response, "Tiket Terbaru")
        self.assertContains(response, "Notifikasi Terbaru")
        self.assertContains(response, "Pintu berbunyi")
        self.assertContains(response, "Tiket baru TKT-0001")

    def test_helper_format_rupiah_dan_persen(self):
        self.assertEqual(format_rupiah(550000), "Rp550.000")
        self.assertEqual(format_rupiah(0), "Rp0")
        self.assertEqual(format_rupiah(1650000), "Rp1.650.000")
        self.assertEqual(format_persen(10.0), "10%")
        self.assertEqual(format_persen(33.3), "33,3%")
