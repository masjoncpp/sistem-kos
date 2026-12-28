"""Pembantu test: pengguna, kamar, hunian, dan tagihan contoh."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.security import create_access_token
from kamar.models import Hunian, Kamar
from tagihan.models import Tagihan

User = get_user_model()


def buat_pengguna(username, password, role):
    user = User.objects.create_user(
        username=username, password=password, role=role
    )
    return user


def token_untuk(user):
    return create_access_token(user)


def header_token(user):
    return {"HTTP_AUTHORIZATION": f"Bearer {token_untuk(user)}"}


def buat_kamar(nomor="01", status="Kosong", harga=550000):
    return Kamar.objects.create(
        nomor=nomor,
        tipe="Standar",
        harga_bulanan=harga,
        status=status,
        fasilitas="Kasur, Lemari, WiFi",
    )


def buat_hunian(penghuni, kamar, masuk=None):
    return Hunian.objects.create(
        penghuni=penghuni,
        kamar=kamar,
        tanggal_masuk=masuk or date(2026, 9, 1),
        aktif=True,
    )


def buat_tagihan(
    penghuni, kamar, periode="2026-12", status="Menunggu", jatuh_tempo=None
):
    return Tagihan.objects.create(
        penghuni=penghuni,
        kamar=kamar,
        periode=periode,
        jumlah=550000,
        jatuh_tempo=jatuh_tempo or (timezone.now().date() + timedelta(days=10)),
        status=status,
    )


def besok():
    return (timezone.now() + timedelta(days=1)).isoformat()
