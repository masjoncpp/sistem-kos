"""Test tagihan, pembayaran manual, dan webhook simulator."""

import json
from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    buat_tagihan,
    header_token,
)
from tagihan import services, simulator_gateway
from tagihan.models import (
    JadwalPengingat,
    Notifikasi,
    Tagihan,
    TransaksiPembayaran,
)

BUKTI_GIF = (
    b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00"
    b"\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
    b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
)


class TagihanTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.ani = buat_pengguna("ani", "ani123", "PENGHUNI")
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )
        self.penjaga = buat_pengguna(
            "penjaga", "penjaga123", "PENJAGA"
        )
        buat_hunian(self.budi, self.kamar)
        self.tagihan = buat_tagihan(self.budi, self.kamar)
        self.tagihan_ani = buat_tagihan(
            self.ani, self.kamar, periode="2026-11"
        )

    def test_penghuni_hanya_melihat_tagihan_sendiri(self):
        response = self.client.get(
            "/api/tagihan/", **header_token(self.budi)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["periode"], "2026-12")

    def test_pemilik_melihat_semua_tagihan(self):
        response = self.client.get(
            "/api/tagihan/", **header_token(self.pemilik)
        )
        self.assertEqual(len(response.json()), 2)

    def test_detail_tagihan_milik_orang_lain_403(self):
        response = self.client.get(
            f"/api/tagihan/{self.tagihan_ani.pk}",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 403)

    def _bayar_manual(self, tagihan_id=None):
        bukti = SimpleUploadedFile(
            "bukti.gif", BUKTI_GIF, content_type="image/gif"
        )
        return self.client.post(
            f"/api/tagihan/{tagihan_id or self.tagihan.pk}/bayar-manual",
            {
                "metode": "MANUAL_TRANSFER",
                "bukti": bukti,
            },
            **header_token(self.budi),
        )

    def test_bayar_manual_201_dan_tagihan_menunggu_verifikasi(self):
        response = self._bayar_manual()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json()["status"], "Menunggu Verifikasi"
        )
        self.tagihan.refresh_from_db()
        self.assertEqual(
            self.tagihan.status, "Menunggu Verifikasi"
        )

    def test_bayar_manual_tagihan_lunas_409(self):
        self.tagihan.status = Tagihan.Status.LUNAS
        self.tagihan.save()
        response = self._bayar_manual()
        self.assertEqual(response.status_code, 409)

    def test_verifikasi_terima_oleh_pemilik_jadi_lunas(self):
        self._bayar_manual()
        transaksi = TransaksiPembayaran.objects.get(
            tagihan=self.tagihan
        )
        response = self.client.post(
            f"/api/tagihan/transaksi/{transaksi.pk}/verifikasi",
            json.dumps({"diterima": True}),
            content_type="application/json",
            **header_token(self.pemilik),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Lunas")
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, "Lunas")

    def test_verifikasi_tolak_oleh_penjaga_kembali_menunggu(self):
        self._bayar_manual()
        transaksi = TransaksiPembayaran.objects.get(
            tagihan=self.tagihan
        )
        response = self.client.post(
            f"/api/tagihan/transaksi/{transaksi.pk}/verifikasi",
            json.dumps(
                {"diterima": False, "alasan": "Bukti buram"}
            ),
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Ditolak")
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, "Menunggu")

    def test_verifikasi_oleh_penghuni_403(self):
        self._bayar_manual()
        transaksi = TransaksiPembayaran.objects.get(
            tagihan=self.tagihan
        )
        response = self.client.post(
            f"/api/tagihan/transaksi/{transaksi.pk}/verifikasi",
            json.dumps({"diterima": True}),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 403)

    def test_verifikasi_transaksi_simulator_409(self):
        transaksi = simulator_gateway.buat_pembayaran_simulator(
            self.tagihan
        )
        response = self.client.post(
            f"/api/tagihan/transaksi/{transaksi.pk}/verifikasi",
            json.dumps({"diterima": True}),
            content_type="application/json",
            **header_token(self.pemilik),
        )
        self.assertEqual(response.status_code, 409)


class SimulatorWebhookTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )
        buat_hunian(self.budi, self.kamar)
        self.tagihan = buat_tagihan(self.budi, self.kamar)

    def _webhook(self, order_id, tanda_tangan, status="settlement"):
        payload = json.dumps(
            {
                "order_id": order_id,
                "status": status,
                "transaction_id": "SIM-TEST123",
            }
        ).encode()
        if tanda_tangan == "benar":
            tanda_tangan = simulator_gateway.buat_tanda_tangan(
                payload
            )
        return self.client.post(
            "/api/tagihan/simulator/webhook",
            payload,
            content_type="application/json",
            HTTP_X_SIMULATOR_SIGNATURE=tanda_tangan,
        )

    def test_simulator_bayar_201(self):
        response = self.client.post(
            "/api/tagihan/simulator/bayar",
            json.dumps({"tagihan_id": self.tagihan.pk}),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["metode"], "SIMULATOR")

    def test_webhook_tanda_tangan_benar_jadi_lunas(self):
        transaksi = simulator_gateway.buat_pembayaran_simulator(
            self.tagihan
        )
        response = self._webhook(transaksi.order_id, "benar")
        self.assertEqual(response.status_code, 200)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, "Lunas")
        transaksi.refresh_from_db()
        self.assertEqual(transaksi.status, "Lunas")

    def test_webhook_tanda_tangan_salah_403(self):
        transaksi = simulator_gateway.buat_pembayaran_simulator(
            self.tagihan
        )
        response = self._webhook(
            transaksi.order_id, "sha512=abcdefpalsu"
        )
        self.assertEqual(response.status_code, 403)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, "Menunggu")

    def test_webhook_order_tidak_ada_404(self):
        response = self._webhook("KOS-TIDAKADA", "benar")
        self.assertEqual(response.status_code, 404)

    def test_webhook_ganda_idempotent_tidak_dobel(self):
        transaksi = simulator_gateway.buat_pembayaran_simulator(
            self.tagihan
        )
        pertama = self._webhook(transaksi.order_id, "benar")
        kedua = self._webhook(transaksi.order_id, "benar")
        self.assertEqual(pertama.status_code, 200)
        self.assertEqual(kedua.status_code, 200)
        self.assertEqual(kedua.json()["detail"], "Notifikasi sudah diproses")
        self.assertEqual(
            TransaksiPembayaran.objects.filter(
                order_id=transaksi.order_id,
                status="Lunas",
            ).count(),
            1,
        )

    def test_webhook_status_gagal_mencatat_gagal(self):
        transaksi = simulator_gateway.buat_pembayaran_simulator(
            self.tagihan
        )
        response = self._webhook(
            transaksi.order_id, "benar", status="deny"
        )
        self.assertEqual(response.status_code, 200)
        transaksi.refresh_from_db()
        self.assertEqual(transaksi.status, "Gagal")
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, "Menunggu")


class LayananTagihanDanAlurWebTest(TestCase):
    def setUp(self):
        self.kamar = buat_kamar("01", status="Terisi")
        self.budi = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.ani = buat_pengguna("ani", "ani123", "PENGHUNI")
        self.pemilik = buat_pengguna("pemilik", "pemilik123", "PEMILIK")
        self.penjaga = buat_pengguna("penjaga", "penjaga123", "PENJAGA")
        buat_hunian(self.budi, self.kamar)
        self.tagihan = buat_tagihan(self.budi, self.kamar, periode="2026-12")

    def test_buat_tagihan_h_min_7_dan_4_pengingat_idempotent(self):
        self.assertEqual(
            services.buat_tagihan_periode_berikut(
                hari_ini=date(2026, 12, 20), hanya_h_min_7=True
            ),
            0,
        )
        dibuat = services.buat_tagihan_periode_berikut(
            hari_ini=date(2026, 12, 25), hanya_h_min_7=True
        )
        self.assertEqual(dibuat, 1)
        tagihan_jan = Tagihan.objects.get(penghuni=self.budi, periode="2027-01")
        self.assertEqual(tagihan_jan.jatuh_tempo, date(2027, 1, 1))
        self.assertEqual(tagihan_jan.pengingat.count(), 4)
        self.assertEqual(
            services.buat_tagihan_periode_berikut(
                hari_ini=date(2026, 12, 25), hanya_h_min_7=True
            ),
            0,
        )
        call_command("buat_tagihan")
        self.assertEqual(
            Tagihan.objects.filter(penghuni=self.budi).count(), 2
        )

    def test_kirim_pengingat_dan_tandai_terlambat(self):
        Tagihan.objects.filter(pk=self.tagihan.pk).update(
            jatuh_tempo=timezone.now().date() + timedelta(days=10)
        )
        self.tagihan.refresh_from_db()
        services._buat_jadwal_pengingat(self.tagihan)
        JadwalPengingat.objects.filter(
            tagihan=self.tagihan, jenis=JadwalPengingat.Jenis.H_MIN_3
        ).update(dijadwalkan_pada=timezone.now() - timedelta(hours=1))
        terkirim = services.buat_pengingat_jatuh_tempo()
        self.assertEqual(terkirim, 1)
        self.assertTrue(
            Notifikasi.objects.filter(
                penerima=self.budi, jenis=Notifikasi.Jenis.TAGIHAN
            ).exists()
        )
        Tagihan.objects.filter(pk=self.tagihan.pk).update(
            jatuh_tempo=timezone.now().date() - timedelta(days=1)
        )
        self.assertEqual(services.tandai_tagihan_terlambat(), 1)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, Tagihan.Status.TERLAMBAT)

        tagihan_lunas = buat_tagihan(
            self.budi, self.kamar, periode="2026-11", status="Lunas"
        )
        services._buat_jadwal_pengingat(tagihan_lunas)
        self.assertEqual(tagihan_lunas.pengingat.count(), 0)
        JadwalPengingat.objects.create(
            tagihan=tagihan_lunas,
            jenis=JadwalPengingat.Jenis.H_MIN_1,
            dijadwalkan_pada=timezone.now() - timedelta(hours=1),
        )
        self.assertEqual(services.buat_pengingat_jatuh_tempo(), 0)

    def test_bayar_bukan_penghuni_aktif_ditolak_403(self):
        tagihan_ani = buat_tagihan(self.ani, self.kamar, periode="2026-10")
        bukti = SimpleUploadedFile(
            "bukti.gif", BUKTI_GIF, content_type="image/gif"
        )
        r_api = self.client.post(
            f"/api/tagihan/{tagihan_ani.pk}/bayar-manual",
            {"metode": "MANUAL_TRANSFER", "bukti": bukti},
            **header_token(self.ani),
        )
        self.assertEqual(r_api.status_code, 403)
        self.client.force_login(self.ani)
        r_web = self.client.post(f"/tagihan/{tagihan_ani.pk}/simulator/")
        self.assertEqual(r_web.status_code, 403)

    def test_alur_web_bayar_manual_tolak_lalu_terima(self):
        self.client.force_login(self.budi)
        bukti1 = SimpleUploadedFile(
            "buram.gif", BUKTI_GIF, content_type="image/gif"
        )
        r_upload = self.client.post(
            f"/tagihan/{self.tagihan.pk}/bayar-manual/",
            {"metode": "MANUAL_TRANSFER", "bukti": bukti1},
        )
        self.assertEqual(r_upload.status_code, 302)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, Tagihan.Status.MENUNGGU_VERIFIKASI)

        r_sim_409 = self.client.post(
            "/api/tagihan/simulator/bayar",
            json.dumps({"tagihan_id": self.tagihan.pk}),
            content_type="application/json",
            **header_token(self.budi),
        )
        self.assertEqual(r_sim_409.status_code, 409)

        tx1 = TransaksiPembayaran.objects.get(tagihan=self.tagihan)
        self.client.force_login(self.penjaga)
        r_tolak = self.client.post(
            f"/tagihan/transaksi/{tx1.pk}/verifikasi/",
            {"aksi": "tolak", "alasan": "Bukti buram"},
        )
        self.assertEqual(r_tolak.status_code, 302)
        self.tagihan.refresh_from_db()
        tx1.refresh_from_db()
        self.assertEqual(tx1.status, TransaksiPembayaran.Status.DITOLAK)
        self.assertEqual(self.tagihan.status, Tagihan.Status.MENUNGGU)

        self.client.force_login(self.budi)
        bukti2 = SimpleUploadedFile(
            "valid.gif", BUKTI_GIF, content_type="image/gif"
        )
        self.client.post(
            f"/tagihan/{self.tagihan.pk}/bayar-manual/",
            {"metode": "MANUAL_QRIS", "bukti": bukti2},
        )
        tx2 = TransaksiPembayaran.objects.filter(
            tagihan=self.tagihan, status=TransaksiPembayaran.Status.MENUNGGU_VERIFIKASI
        ).first()
        self.client.force_login(self.pemilik)
        self.client.post(
            f"/tagihan/transaksi/{tx2.pk}/verifikasi/",
            {"aksi": "terima"},
        )
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, Tagihan.Status.LUNAS)
        self.assertEqual(
            Notifikasi.objects.filter(
                penerima=self.budi, jenis=Notifikasi.Jenis.PEMBAYARAN
            ).count(),
            2,
        )

    def test_alur_web_simulator_gagal_lalu_berhasil(self):
        self.client.force_login(self.budi)
        r_mulai1 = self.client.post(f"/tagihan/{self.tagihan.pk}/simulator/")
        self.assertEqual(r_mulai1.status_code, 302)
        url1 = r_mulai1["Location"]
        r_gagal = self.client.post(url1, {"hasil": "gagal"})
        self.assertEqual(r_gagal.status_code, 200)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, Tagihan.Status.MENUNGGU)

        r_mulai2 = self.client.post(f"/tagihan/{self.tagihan.pk}/simulator/")
        url2 = r_mulai2["Location"]
        r_sukses = self.client.post(url2, {"hasil": "berhasil"})
        self.assertEqual(r_sukses.status_code, 200)
        self.tagihan.refresh_from_db()
        self.assertEqual(self.tagihan.status, Tagihan.Status.LUNAS)
        self.assertTrue(
            Notifikasi.objects.filter(
                penerima=self.budi, jenis=Notifikasi.Jenis.PEMBAYARAN
            ).exists()
        )

    def test_celery_beat_tasks_terdaftar_di_registry(self):
        from config.celery import app as celery_app

        terdaftar = set(celery_app.tasks.keys())
        self.assertIn("config.tasks.buat_tagihan_bulanan", terdaftar)
        self.assertIn("config.tasks.kirim_pengingat", terdaftar)
        self.assertIn("config.tasks.tandai_terlambat", terdaftar)
