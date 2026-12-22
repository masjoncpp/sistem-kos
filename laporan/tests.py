"""Test rekap bulanan, dashboard final pemilik, PDF, CSV, dan JSON."""

import json
from datetime import datetime, timedelta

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
        """Siapkan 4 kamar (50% terisi), tagihan 2026-10 & 2026-11, dan tiket lintas bulan."""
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

        # Tiket periode 2026-11:
        # 2 Open (1 lewat SLA), 1 In Progress (lewat SLA), 1 Closed (deadline lewat, bukan lewat SLA)
        zona = timezone.get_current_timezone()
        sekarang = timezone.now()
        waktu_nov = timezone.make_aware(datetime(2026, 11, 15, 10, 0), zona)
        waktu_okt = timezone.make_aware(datetime(2026, 10, 10, 9, 0), zona)

        tiket_nov_open = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu redup",
            deskripsi="Lampu kamar berkedip.",
            prioritas="Rendah",
            status="Open",
        )
        TiketKomplain.objects.filter(pk=tiket_nov_open.pk).update(
            created_at=waktu_nov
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
            created_at=waktu_nov,
            sla_deadline=sekarang - timedelta(hours=3),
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
            created_at=waktu_nov,
            sla_deadline=sekarang - timedelta(hours=1),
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
            created_at=waktu_nov,
            sla_deadline=sekarang - timedelta(hours=5),
        )

        # Tiket di luar 2026-11 (2026-10, Open & Lewat SLA) yang tidak boleh ikut hitungan 2026-11
        tiket_okt = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Stop kontak longgar",
            deskripsi="Stop kontak di sebelah meja longgar.",
            prioritas="Tinggi",
            status="Open",
        )
        TiketKomplain.objects.filter(pk=tiket_okt.pk).update(
            created_at=waktu_okt,
            sla_deadline=sekarang - timedelta(hours=4),
        )

    def _decode_pdf(self, response):
        return (
            response.content.decode("latin-1")
            .replace(r"\(", "(")
            .replace(r"\)", ")")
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
        # Hanya tiket periode 2026-11 (tiket 2026-10 tidak ikut dihitung)
        self.assertEqual(data["tiket_per_status"]["Open"], 2)
        self.assertEqual(data["tiket_per_status"]["In Progress"], 1)
        self.assertEqual(data["tiket_per_status"]["Closed"], 1)
        self.assertEqual(data["tiket_lewat_sla"], 2)
        self.assertEqual(
            data["pemasukan_bulanan"],
            [{"periode": "2026-11", "total": 1650000}],
        )

        resp_html = self.client.get("/laporan/rekap/?periode=2026-11")
        self.assertEqual(resp_html.status_code, 200)
        self.assertContains(resp_html, "Rp1.650.000")
        self.assertContains(resp_html, "Rp1.100.000")
        self.assertContains(resp_html, "Rp550.000")
        self.assertContains(resp_html, "50%")
        self.assertContains(resp_html, "Ringkasan Tiket Aduan (2026-11)")
        self.assertContains(resp_html, "Lewat SLA")
        self.assertContains(resp_html, "/laporan/rekap.pdf?periode=2026-11")

    def test_rekap_tiket_diluar_periode_tidak_dihitung(self):
        self._siapkan_skenario_rekap_lengkap()
        self.client.force_login(self.pemilik)

        # Periode 2026-10 hanya berisi 1 tiket Open yang lewat SLA
        resp_okt = self.client.get("/api/laporan/rekap/?periode=2026-10")
        self.assertEqual(resp_okt.status_code, 200)
        data_okt = resp_okt.json()
        self.assertEqual(data_okt["tiket_per_status"]["Open"], 1)
        self.assertEqual(data_okt["tiket_per_status"]["In Progress"], 0)
        self.assertEqual(data_okt["tiket_per_status"]["Closed"], 0)
        self.assertEqual(data_okt["tiket_lewat_sla"], 1)

        # Periode tanpa tiket (2026-12) tidak boleh tercemar tiket 2026-10 / 2026-11
        resp_des = self.client.get("/api/laporan/rekap/?periode=2026-12")
        self.assertEqual(resp_des.status_code, 200)
        data_des = resp_des.json()
        self.assertEqual(data_des["tiket_per_status"]["Open"], 0)
        self.assertEqual(data_des["tiket_per_status"]["In Progress"], 0)
        self.assertEqual(data_des["tiket_per_status"]["Closed"], 0)
        self.assertEqual(data_des["tiket_lewat_sla"], 0)

        # Semua Periode menghitung seluruh 5 tiket (3 Open, 1 In Progress, 1 Closed, 3 Lewat SLA)
        resp_semua = self.client.get("/api/laporan/rekap/?periode=semua")
        self.assertEqual(resp_semua.status_code, 200)
        data_semua = resp_semua.json()
        self.assertEqual(data_semua["tiket_per_status"]["Open"], 3)
        self.assertEqual(data_semua["tiket_per_status"]["In Progress"], 1)
        self.assertEqual(data_semua["tiket_per_status"]["Closed"], 1)
        self.assertEqual(data_semua["tiket_lewat_sla"], 3)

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

        isi_pdf = self._decode_pdf(resp_pdf)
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
            "Ringkasan Tiket Aduan (2026-11)",
            "Open: 2",
            "In Progress: 1",
            "Closed: 1",
            "Lewat SLA: 2",
            "2026-11: Rp1.650.000",
        ]:
            self.assertIn(teks, isi_pdf)
        self.assertNotIn("2026-10: Rp550.000", isi_pdf)

    def test_rekap_pdf_satu_periode_dan_semua_periode(self):
        self._siapkan_skenario_rekap_lengkap()
        self.client.force_login(self.pemilik)

        # PDF satu periode hanya memuat bulan yang dipilih
        resp_satu = self.client.get("/laporan/rekap.pdf?periode=2026-10")
        self.assertEqual(resp_satu.status_code, 200)
        self.assertEqual(resp_satu["Content-Type"], "application/pdf")
        isi_satu = self._decode_pdf(resp_satu)
        self.assertIn("Periode: 2026-10", isi_satu)
        self.assertIn("2026-10: Rp550.000", isi_satu)
        self.assertNotIn("2026-11: Rp1.650.000", isi_satu)

        # PDF semua periode (baik tanpa parameter maupun ?periode=semua) memuat semua bulan
        for url in ("/laporan/rekap.pdf", "/laporan/rekap.pdf?periode=semua"):
            resp_semua = self.client.get(url)
            self.assertEqual(resp_semua.status_code, 200)
            self.assertEqual(resp_semua["Content-Type"], "application/pdf")
            isi_semua = self._decode_pdf(resp_semua)
            self.assertIn("Periode: Semua Periode", isi_semua)
            self.assertIn("Total Pemasukan Lunas: Rp2.200.000", isi_semua)
            self.assertIn("2026-10: Rp550.000", isi_semua)
            self.assertIn("2026-11: Rp1.650.000", isi_semua)
            self.assertIn("Open: 3", isi_semua)
            self.assertIn("Lewat SLA: 3", isi_semua)

    def test_periode_tidak_valid_fallback_semua_periode(self):
        self._siapkan_skenario_rekap_lengkap()
        self.client.force_login(self.pemilik)

        resp_web = self.client.get("/laporan/rekap/?periode=abc")
        self.assertEqual(resp_web.status_code, 200)
        self.assertEqual(resp_web.context["periode_terpilih"], "semua")
        self.assertEqual(
            resp_web.context["rekap"]["periode_label"], "Semua Periode"
        )
        self.assertEqual(resp_web.context["rekap"]["pemasukan"], 2200000)
        self.assertContains(resp_web, "Semua Periode")
        self.assertContains(resp_web, "Rp2.200.000")
        self.assertContains(resp_web, "/laporan/rekap.pdf?periode=semua")

        resp_pdf = self.client.get("/laporan/rekap.pdf?periode=abc")
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf["Content-Type"], "application/pdf")
        isi_pdf = self._decode_pdf(resp_pdf)
        self.assertIn("Periode: Semua Periode", isi_pdf)
        self.assertIn("Total Pemasukan Lunas: Rp2.200.000", isi_pdf)
        self.assertIn("2026-10: Rp550.000", isi_pdf)
        self.assertIn("2026-11: Rp1.650.000", isi_pdf)

        resp_json = self.client.get("/api/laporan/rekap/?periode=abc")
        self.assertEqual(resp_json.status_code, 200)
        self.assertEqual(resp_json.json()["periode_label"], "Semua Periode")
        self.assertEqual(resp_json.json()["pemasukan"], 2200000)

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
        # Grafik pemasukan di dashboard tetap memuat semua bulan
        grafik_pemasukan = json.loads(response.context["grafik_pemasukan"])
        periode_grafik = [row["periode"] for row in grafik_pemasukan]
        self.assertIn("2026-11", periode_grafik)
        self.assertIn(periode_ini, periode_grafik)

        okupansi_json = json.loads(response.context["grafik_okupansi"])
        self.assertEqual(okupansi_json, {"terisi": 1, "kosong": 1})
        self.assertContains(response, "Pemasukan Bulan Ini")
        self.assertContains(response, "Tagihan Belum Lunas")
        self.assertNotContains(response, "Tagihan Menunggu")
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
