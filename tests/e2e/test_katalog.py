"""Test end to end katalog kamar dengan Playwright Python.

Jalankan server dulu dengan python manage.py runserver, lalu
jalankan pytest tests/e2e/test_katalog.py. Playwright tidak
perlu terpasang saat pengujian Django biasa, file ini hanya
diperiksa sintaksnya dengan py_compile.

Skenario: tamu membuka katalog, login sebagai penghuni,
membuka detail kamar, lalu mengajukan survei.
"""

from playwright.sync_api import Page, expect


def test_katalog_sebagai_tamu(page: Page):
    page.goto("http://127.0.0.1:8000/")
    expect(page.get_by_text("Katalog Kamar")).to_be_visible()
    expect(page.get_by_text("Kamar 01")).to_be_visible()
    expect(page.get_by_text("Rp550.000")).to_be_visible()


def test_login_dan_detail_kamar(page: Page):
    page.goto("http://127.0.0.1:8000/login/")
    page.fill("#id_username", "budi")
    page.fill("#id_password", "budi123")
    page.get_by_role("button", name="Masuk").click()
    expect(page.get_by_text("budi")).to_be_visible()
    page.goto("http://127.0.0.1:8000/kamar/1/")
    expect(page.get_by_text("Kamar 01")).to_be_visible()
    expect(
        page.get_by_role("button", name="Ajukan Survei")
    ).to_be_visible()
