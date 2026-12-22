"""Test tagihan, pembayaran manual, dan webhook simulator."""

import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from accounts.test_helpers import (
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    buat_tagihan,
    header_token,
)
from tagihan import simulator_gateway
from tagihan.models import Tagihan, TransaksiPembayaran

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
