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
from tagihan.models import ParameterSistem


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

    def test_filter_katalog_api_status_fasilitas_harga(self):
        with self.captureOnCommitCallbacks(execute=True):
            Kamar.objects.create(
                nomor="02",
                tipe="AC",
                harga_bulanan=650000,
                status=Kamar.Status.TERISI,
                fasilitas="Kasur, AC, WiFi",
            )
        r_kosong = self.client.get("/api/kamar/?status=Kosong")
        self.assertEqual(r_kosong.status_code, 200)
        self.assertEqual(len(r_kosong.json()), 1)
        self.assertEqual(r_kosong.json()[0]["nomor"], "01")

        r_ac = self.client.get("/api/kamar/?fasilitas=ac")
        self.assertEqual(len(r_ac.json()), 1)
        self.assertEqual(r_ac.json()[0]["nomor"], "02")

        r_min = self.client.get("/api/kamar/?harga_min=600000")
        self.assertEqual(len(r_min.json()), 1)
        self.assertEqual(r_min.json()[0]["nomor"], "02")

        r_maks = self.client.get("/api/kamar/?harga_maks=550000")
        self.assertEqual(len(r_maks.json()), 1)
        self.assertEqual(r_maks.json()[0]["nomor"], "01")

    def test_filter_katalog_web(self):
        Kamar.objects.create(
            nomor="02",
            tipe="Standar",
            harga_bulanan=550000,
            status=Kamar.Status.TERISI,
            fasilitas="Kasur, WiFi",
        )
        r1 = self.client.get(
            "/katalog/?status=Kosong&fasilitas=Kasur&harga_maks=550000"
        )
        self.assertEqual(r1.status_code, 200)
        self.assertContains(r1, "Kamar 01")
        self.assertNotContains(r1, "Kamar 02")

        r2 = self.client.get("/katalog/?harga_maks=400000")
        self.assertEqual(r2.status_code, 200)
        self.assertContains(
            r2, "Tidak ada kamar yang sesuai dengan filter pencarian."
        )

    def test_landing_page_tanpa_nomor_wa_tidak_mengarang_nomor(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "landing.html")
        self.assertContains(response, "Kost Bapak Sugiono")
        self.assertContains(response, "Katalog Kamar")
        self.assertContains(response, "Kamar 01")
        self.assertContains(response, "Rp550.000")
        self.assertContains(response, "Siapkan Pesan WhatsApp")
        self.assertContains(response, "Nomor WhatsApp belum diatur.")
        self.assertNotContains(response, "https://wa.me/")

    def test_landing_page_dengan_nomor_wa_dari_parameter(self):
        ParameterSistem.objects.create(
            kunci="NOMOR_WHATSAPP",
            nilai="081234567890",
            keterangan="Nomor uji WhatsApp",
        )
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pesan via WhatsApp")
        self.assertContains(response, "https://wa.me/6281234567890?text=")
        self.assertNotContains(response, "Nomor WhatsApp belum diatur.")

    def test_landing_page_dengan_filter_tetap_pakai_katalog(self):
        response = self.client.get("/?status=Kosong")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "katalog.html")
        self.assertContains(response, "Kamar 01")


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

    def test_booking_web_tanpa_login_redirect(self):
        response = self.client.post(
            f"/kamar/{self.kamar.pk}/booking/",
            {
                "nama": "Budi",
                "no_hp": "081234567890",
                "tanggal_survai": "2026-12-24T10:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_booking_web_berhasil_dan_halaman_booking(self):
        self.client.force_login(self.penghuni)
        response = self.client.post(
            f"/kamar/{self.kamar.pk}/booking/",
            {
                "nama": "Budi",
                "no_hp": "081234567890",
                "tanggal_survai": "2026-12-24T10:00",
                "catatan": "Survei pagi",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/booking/")
        self.assertEqual(BookingSurvei.objects.count(), 1)
        booking = BookingSurvei.objects.first()
        self.assertEqual(booking.status, BookingSurvei.Status.MENUNGGU)
        halaman = self.client.get("/booking/")
        self.assertEqual(halaman.status_code, 200)
        self.assertContains(halaman, "Kamar 01")

    def test_booking_web_kamar_terisi_ditolak(self):
        self.kamar.status = Kamar.Status.TERISI
        self.kamar.save()
        self.client.force_login(self.penghuni)
        response = self.client.post(
            f"/kamar/{self.kamar.pk}/booking/",
            {
                "nama": "Budi",
                "no_hp": "081234567890",
                "tanggal_survai": "2026-12-24T10:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BookingSurvei.objects.count(), 0)

    def test_konfirmasi_booking_web_oleh_pemilik_dan_penghuni_403(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        self.client.force_login(self.penghuni)
        resp_403 = self.client.post(f"/booking/{booking.pk}/konfirmasi/")
        self.assertEqual(resp_403.status_code, 403)

        self.client.force_login(self.pemilik)
        resp_ok = self.client.post(f"/booking/{booking.pk}/konfirmasi/")
        self.assertEqual(resp_ok.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingSurvei.Status.DIKONFIRMASI)

    def test_konfirmasi_booking_web_lewat_24_jam_ditolak(self):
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
        self.client.force_login(self.pemilik)
        self.client.post(f"/booking/{booking.pk}/konfirmasi/")
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingSurvei.Status.MENUNGGU)

    def test_tolak_booking_web_oleh_penjaga(self):
        booking = BookingSurvei.objects.create(
            kamar=self.kamar,
            dibuat_oleh=self.penghuni,
            nama="Budi",
            no_hp="081234567890",
            tanggal_survai=timezone.now() + timedelta(days=1),
        )
        self.client.force_login(self.penjaga)
        resp = self.client.post(f"/booking/{booking.pk}/tolak/")
        self.assertEqual(resp.status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingSurvei.Status.DITOLAK)
