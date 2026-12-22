"""Test katalog kamar, cache, dan booking survei."""

import json
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from accounts.test_helpers import (
    besok,
    buat_hunian,
    buat_kamar,
    buat_pengguna,
    header_token,
)
from kamar import cache_utils
from kamar.models import BookingSurvei, Kamar


class KatalogTest(TestCase):
    def setUp(self):
        cache.clear()
        self.kamar = buat_kamar("01")

    def test_katalog_publik_200(self):
        response = self.client.get("/api/kamar/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["nomor"], "01")
        self.assertEqual(response.json()[0]["harga_bulanan"], 550000)

    def test_katalog_miss_lalu_hit(self):
        with self.assertNumQueries(1):
            self.client.get("/api/kamar/")
        self.assertIsNotNone(
            cache.get(cache_utils.DAFTAR_KAMAR_KEY)
        )
        with self.assertNumQueries(0):
            response = self.client.get("/api/kamar/")
        self.assertEqual(response.status_code, 200)

    def test_detail_miss_lalu_hit(self):
        with self.assertNumQueries(1):
            self.client.get(f"/api/kamar/{self.kamar.pk}")
        with self.assertNumQueries(0):
            response = self.client.get(f"/api/kamar/{self.kamar.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nomor"], "01")

    def test_detail_kamar_tidak_ada_404(self):
        response = self.client.get("/api/kamar/999")
        self.assertEqual(response.status_code, 404)

    def test_invalidasi_cache_setelah_kamar_berubah(self):
        self.client.get("/api/kamar/")
        self.assertEqual(len(self.client.get("/api/kamar/").json()), 1)
        with self.captureOnCommitCallbacks(execute=True):
            buat_kamar("02")
        self.assertEqual(len(self.client.get("/api/kamar/").json()), 2)


class BookingTest(TestCase):
    def setUp(self):
        cache.clear()
        self.kamar = buat_kamar("01")
        self.penghuni = buat_pengguna("budi", "budi123", "PENGHUNI")
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )
        self.penjaga = buat_pengguna(
            "penjaga", "penjaga123", "PENJAGA"
        )

    def _booking_body(self):
        return json.dumps(
            {
                "kamar_id": self.kamar.pk,
                "nama": "Budi",
                "no_hp": "081234567890",
                "tanggal_survai": besok(),
            }
        )

    def test_booking_201_sebagai_penghuni(self):
        response = self.client.post(
            "/api/kamar/booking",
            self._booking_body(),
            content_type="application/json",
            **header_token(self.penghuni),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "Menunggu")

    def test_booking_tanpa_token_401(self):
        response = self.client.post(
            "/api/kamar/booking",
            self._booking_body(),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_booking_kamar_terisi_409(self):
        self.kamar.status = Kamar.Status.TERISI
        self.kamar.save()
        response = self.client.post(
            "/api/kamar/booking",
            self._booking_body(),
            content_type="application/json",
            **header_token(self.penghuni),
        )
        self.assertEqual(response.status_code, 409)

    def test_konfirmasi_oleh_pemilik_200(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        response = self.client.patch(
            f"/api/kamar/booking/{booking.pk}/konfirmasi",
            content_type="application/json",
            **header_token(self.pemilik),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Dikonfirmasi")

    def test_konfirmasi_oleh_penghuni_403(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        response = self.client.patch(
            f"/api/kamar/booking/{booking.pk}/konfirmasi",
            content_type="application/json",
            **header_token(self.penghuni),
        )
        self.assertEqual(response.status_code, 403)

    def test_konfirmasi_lewat_24_jam_409(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        BookingSurvei.objects.filter(pk=booking.pk).update(
            created_at=timezone.now() - timedelta(hours=25)
        )
        response = self.client.patch(
            f"/api/kamar/booking/{booking.pk}/konfirmasi",
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(response.status_code, 409)

    def test_tolak_oleh_penjaga_200(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        response = self.client.patch(
            f"/api/kamar/booking/{booking.pk}/tolak",
            content_type="application/json",
            **header_token(self.penjaga),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Ditolak")

    def test_daftar_booking_penghuni_hanya_milik_sendiri(self):
        lain = buat_pengguna("ani", "ani123", "PENGHUNI")
        BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        response = self.client.get(
            "/api/kamar/booking", **header_token(lain)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 0)
        response = self.client.get(
            "/api/kamar/booking", **header_token(self.pemilik)
        )
        self.assertEqual(len(response.json()), 1)
