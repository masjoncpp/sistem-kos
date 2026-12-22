"""Test autentikasi JWT: login, token salah, dan /me."""

import json

from django.test import TestCase

from accounts.test_helpers import buat_pengguna, header_token


class AuthTest(TestCase):
    def setUp(self):
        self.pemilik = buat_pengguna(
            "pemilik", "pemilik123", "PEMILIK"
        )

    def test_login_berhasil_mengembalikan_token(self):
        response = self.client.post(
            "/api/auth/login",
            json.dumps(
                {"username": "pemilik", "password": "pemilik123"}
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["token_type"], "bearer")
        self.assertTrue(data["access_token"])

    def test_login_password_salah_401(self):
        response = self.client.post(
            "/api/auth/login",
            json.dumps(
                {"username": "pemilik", "password": "salah"}
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_me_dengan_token_200(self):
        response = self.client.get(
            "/api/auth/me", **header_token(self.pemilik)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "pemilik")
        self.assertEqual(response.json()["role"], "PEMILIK")

    def test_me_tanpa_token_401(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_me_token_palsu_401(self):
        response = self.client.get(
            "/api/auth/me",
            HTTP_AUTHORIZATION="Bearer token-palsu",
        )
        self.assertEqual(response.status_code, 401)
