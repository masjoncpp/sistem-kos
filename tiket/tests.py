"""Test tiket komplain: hanya penghuni aktif boleh membuat."""

import json
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.utils import timezone

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    header_token,
)
from kamar.models import Hunian
from tagihan.models import Notifikasi
from tiket.models import (
    CatatanLogInsiden,
    DetailBarangHilang,
    LogInsidenKehilangan,
    TiketKomplain,
    TindakLanjut,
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

    def test_sla_tiga_prioritas_tinggi_sedang_rendah(self):
        for prioritas, respons_jam, selesai_jam in [
            ("Tinggi", 2, 24),
            ("Sedang", 8, 72),
            ("Rendah", 24, 168),
        ]:
            resp = self.client.post(
                "/api/tiket/",
                json.dumps(
                    {
                        "judul": f"Aduan {prioritas}",
                        "deskripsi": "Detail aduan fasilitas.",
                        "prioritas": prioritas,
                    }
                ),
                content_type="application/json",
                **header_token(self.budi),
            )
            self.assertEqual(resp.status_code, 201)
            data = resp.json()
            self.assertEqual(data["sla_respons_jam"], respons_jam)
            self.assertEqual(data["sla_selesai_jam"], selesai_jam)
            tiket = TiketKomplain.objects.get(pk=data["id"])
            selisih = tiket.sla_deadline - tiket.created_at
            self.assertAlmostEqual(
                selisih.total_seconds(),
                timedelta(hours=selesai_jam).total_seconds(),
                delta=5,
            )

    def test_buat_tiket_hunian_tidak_aktif_ditolak_403(self):
        Hunian.objects.filter(penghuni=self.budi).update(aktif=False)
        resp_api = self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(resp_api.status_code, 403)
        self.client.force_login(self.budi)
        resp_web = self.client.post(
            "/tiket/buat/",
            {
                "judul": "Keran bocor",
                "deskripsi": "Menetes terus.",
                "prioritas": "Tinggi",
            },
        )
        self.assertEqual(resp_web.status_code, 403)

    def test_alur_web_buat_tiket_penghuni_aktif_dan_tolak_non_aktif(self):
        self.client.force_login(self.ani)
        r_403 = self.client.post(
            "/tiket/buat/",
            {
                "judul": "Lampu redup",
                "deskripsi": "Butuh penggantian.",
                "prioritas": "Rendah",
            },
        )
        self.assertEqual(r_403.status_code, 403)
        self.assertEqual(TiketKomplain.objects.count(), 0)

        self.client.force_login(self.budi)
        r_ok = self.client.post(
            "/tiket/buat/",
            {
                "judul": "Keran bocor",
                "deskripsi": "Keran kamar mandi bocor.",
                "prioritas": "Tinggi",
            },
        )
        self.assertEqual(r_ok.status_code, 302)
        self.assertEqual(r_ok["Location"], "/tiket/")
        tiket = TiketKomplain.objects.get(penghuni=self.budi)
        self.assertEqual(tiket.sla_respons_jam, 2)
        self.assertEqual(tiket.sla_selesai_jam, 24)

    def test_alur_web_tindak_lanjut_dan_status_open_in_progress_closed(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Lampu mati",
            deskripsi="Lampu kamar mati.",
            prioritas="Sedang",
        )
        self.client.force_login(self.budi)
        self.assertEqual(
            self.client.post(
                f"/tiket/{tiket.pk}/status/", {"status": "In Progress"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                f"/tiket/{tiket.pk}/tindak-lanjut/", {"pesan": "Cepat ya."}
            ).status_code,
            403,
        )

        self.client.force_login(self.penjaga)
        r_lanjut = self.client.post(
            f"/tiket/{tiket.pk}/tindak-lanjut/",
            {"pesan": "Teknisi sedang menuju kamar."},
        )
        self.assertEqual(r_lanjut.status_code, 302)
        self.assertEqual(tiket.tindak_lanjut.count(), 1)

        r_prog = self.client.post(
            f"/tiket/{tiket.pk}/status/", {"status": "In Progress"}
        )
        self.assertEqual(r_prog.status_code, 302)
        tiket.refresh_from_db()
        self.assertEqual(tiket.status, "In Progress")
        self.assertIsNone(tiket.ditutup_pada)

        r_close = self.client.post(
            f"/tiket/{tiket.pk}/status/", {"status": "Closed"}
        )
        self.assertEqual(r_close.status_code, 302)
        tiket.refresh_from_db()
        self.assertEqual(tiket.status, "Closed")
        self.assertIsNotNone(tiket.ditutup_pada)
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=self.budi, jenis=Notifikasi.Jenis.TIKET
            ).count(),
            3,
        )

    def test_transisi_status_ditolak_dan_tindak_lanjut_closed_ditolak(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Stopkontak rusak",
            deskripsi="Stopkontak dekat meja longgar.",
            prioritas="Sedang",
        )
        res_ip = self.client.patch(
            f"/api/tiket/{tiket.id}",
            json.dumps({"status": "In Progress"}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(res_ip.status_code, 200)

        self.client.force_login(self.penjaga)
        self.client.post(
            f"/tiket/{tiket.id}/status/",
            {"status": "Open"},
        )
        tiket.refresh_from_db()
        self.assertEqual(tiket.status, "In Progress")

        res_close = self.client.patch(
            f"/api/tiket/{tiket.id}",
            json.dumps({"status": "Closed"}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(res_close.status_code, 200)

        res_reopen = self.client.patch(
            f"/api/tiket/{tiket.id}",
            json.dumps({"status": "In Progress"}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(res_reopen.status_code, 409)

        res_lanjut = self.client.post(
            f"/api/tiket/{tiket.id}/tindak-lanjut",
            json.dumps({"pesan": "Coba tambah setelah closed"}),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(res_lanjut.status_code, 409)

        self.client.post(
            f"/tiket/{tiket.id}/tindak-lanjut/",
            {"pesan": "Tindak lanjut web setelah closed"},
        )
        self.assertEqual(TindakLanjut.objects.filter(tiket=tiket).count(), 0)

    def test_notifikasi_pengelola_saat_tiket_baru_dibuat(self):
        pemilik = buat_pengguna("pemilik_tiket", "pemilik123", "PEMILIK")
        res_api = self.client.post(
            "/api/tiket/",
            self._buat_body(),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(res_api.status_code, 201)
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=self.penjaga, jenis=Notifikasi.Jenis.TIKET
            ).count(),
            1,
        )
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=pemilik, jenis=Notifikasi.Jenis.TIKET
            ).count(),
            1,
        )

        self.client.force_login(self.budi)
        res_web = self.client.post(
            "/tiket/buat/",
            {
                "judul": "Kunci patah",
                "deskripsi": "Kunci pintu kamar sulit diputar.",
                "prioritas": "Tinggi",
            },
        )
        self.assertEqual(res_web.status_code, 302)
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=self.penjaga, jenis=Notifikasi.Jenis.TIKET
            ).count(),
            2,
        )
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=pemilik, jenis=Notifikasi.Jenis.TIKET
            ).count(),
            2,
        )

    def test_properti_dan_label_melewati_sla(self):
        tiket = TiketKomplain.objects.create(
            penghuni=self.budi,
            kamar=self.kamar,
            judul="Air mati",
            deskripsi="Aliran air kamar mandi berhenti.",
            prioritas="Tinggi",
        )
        TiketKomplain.objects.filter(pk=tiket.pk).update(
            sla_deadline=timezone.now() - timedelta(hours=1)
        )
        tiket.refresh_from_db()
        self.assertTrue(tiket.melewati_sla)

        self.client.force_login(self.budi)
        res_open = self.client.get("/tiket/")
        self.assertEqual(res_open.status_code, 200)
        self.assertContains(res_open, "Lewat SLA")

        tiket.status = TiketKomplain.Status.CLOSED
        tiket.ditutup_pada = timezone.now()
        tiket.save(update_fields=["status", "ditutup_pada"])
        self.assertFalse(tiket.melewati_sla)

        res_closed = self.client.get("/tiket/")
        self.assertEqual(res_closed.status_code, 200)
        self.assertNotContains(res_closed, "Lewat SLA")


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

    def test_log_insiden_append_only_tidak_bisa_dihapus_br05(self):
        from datetime import date

        log = LogInsidenKehilangan.objects.create(
            pelapor=self.budi,
            kamar=self.kamar,
            judul="Kunci hilang",
            deskripsi="Kunci cadangan hilang.",
            tanggal_kejadian=date(2026, 12, 21),
        )
        catatan = CatatanLogInsiden.objects.create(
            log=log, penulis=self.budi, catatan="Dilaporkan ke penjaga."
        )
        barang = DetailBarangHilang.objects.create(
            log=log, nama_barang="Kunci kamar", perkiraan_nilai=50000
        )
        with self.assertRaises(PermissionDenied):
            catatan.delete()
        with self.assertRaises(PermissionDenied):
            barang.delete()
        with self.assertRaises(PermissionDenied):
            log.delete()
