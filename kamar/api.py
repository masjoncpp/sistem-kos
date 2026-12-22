"""REST API kamar, booking survei, dan autentikasi.

GET  /api/kamar            : katalog kamar, publik, cache-aside.
GET  /api/kamar/{id}       : detail kamar, publik, cache-aside.
POST /api/kamar/booking    : ajukan survei, butuh JWT.
GET  /api/kamar/booking    : daftar booking, milik sendiri atau semua.
PATCH /api/kamar/booking/{id}/konfirmasi : pemilik atau penjaga, maks 24 jam.
PATCH /api/kamar/booking/{id}/tolak      : pemilik atau penjaga.

Urutan pendaftaran rute penting: rute booking yang literal
didaftarkan sebelum rute detail {kamar_id} supaya /booking
tidak dibaca sebagai id kamar.
"""

from datetime import datetime

from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja import NinjaAPI, Router, Schema
from ninja.errors import HttpError

from accounts.api import router as auth_router
from accounts.auth import jwt_auth
from accounts.permissions import is_pengelola, require_pengelola
from kamar import cache_utils
from kamar.models import BookingSurvei, Kamar
from tagihan.api import router as tagihan_router
from tiket.api import router as tiket_router

api = NinjaAPI(title="Sistem Informasi Kos API", version="1.0")
api.add_router("/auth/", auth_router)
api.add_router("/tagihan/", tagihan_router)
api.add_router("/tiket/", tiket_router)

router = Router(tags=["Kamar"])


class KamarOut(Schema):
    id: int
    nomor: str
    tipe: str
    harga_bulanan: int
    status: str
    fasilitas: str
    deskripsi: str
    foto_url: str | None = None


class BookingIn(Schema):
    kamar_id: int
    nama: str
    no_hp: str
    tanggal_survai: datetime
    catatan: str = ""


class BookingOut(Schema):
    id: int
    kamar_id: int
    kamar_nomor: str
    nama: str
    no_hp: str
    tanggal_survai: str
    status: str
    created_at: str


def kamar_to_dict(kamar):
    foto_url = None
    if kamar.foto:
        foto_url = kamar.foto.url
    return {
        "id": kamar.id,
        "nomor": kamar.nomor,
        "tipe": kamar.tipe,
        "harga_bulanan": kamar.harga_bulanan,
        "status": kamar.status,
        "fasilitas": kamar.fasilitas,
        "deskripsi": kamar.deskripsi,
        "foto_url": foto_url,
    }


def booking_to_dict(booking):
    return {
        "id": booking.id,
        "kamar_id": booking.kamar_id,
        "kamar_nomor": booking.kamar.nomor,
        "nama": booking.nama,
        "no_hp": booking.no_hp,
        "tanggal_survai": booking.tanggal_survai.isoformat(),
        "status": booking.status,
        "created_at": booking.created_at.isoformat(),
    }


@router.get("/", response=list[KamarOut])
def daftar_kamar(
    request,
    status: str | None = None,
    fasilitas: str | None = None,
    harga_min: int | None = None,
    harga_maks: int | None = None,
):
    data = cache.get(cache_utils.DAFTAR_KAMAR_KEY)
    if data is None:
        data = [kamar_to_dict(k) for k in Kamar.objects.all()]
        cache.set(
            cache_utils.DAFTAR_KAMAR_KEY, data, cache_utils.TTL_DAFTAR_KAMAR
        )
    if status and status.strip():
        target = status.strip().lower()
        data = [d for d in data if d["status"].lower() == target]
    if fasilitas and fasilitas.strip():
        cari = fasilitas.strip().lower()
        data = [d for d in data if cari in d["fasilitas"].lower()]
    if harga_min is not None:
        data = [d for d in data if d["harga_bulanan"] >= harga_min]
    if harga_maks is not None:
        data = [d for d in data if d["harga_bulanan"] <= harga_maks]
    return data


@router.post("/booking", auth=jwt_auth, response={201: BookingOut})
def ajukan_booking(request, payload: BookingIn):
    kamar = get_object_or_404(Kamar, pk=payload.kamar_id)
    if kamar.status != Kamar.Status.KOSONG:
        raise HttpError(409, "Kamar sudah terisi")
    booking = BookingSurvei.objects.create(
        kamar=kamar,
        dibuat_oleh=request.auth,
        nama=payload.nama,
        no_hp=payload.no_hp,
        tanggal_survai=payload.tanggal_survai,
        catatan=payload.catatan,
    )
    return 201, booking_to_dict(booking)


@router.get("/booking", auth=jwt_auth, response=list[BookingOut])
def daftar_booking(request):
    user = request.auth
    if is_pengelola(user):
        bookings = BookingSurvei.objects.select_related("kamar").all()
    else:
        bookings = BookingSurvei.objects.select_related("kamar").filter(
            dibuat_oleh=user
        )
    return [booking_to_dict(b) for b in bookings]


@router.patch(
    "/booking/{booking_id}/konfirmasi",
    auth=jwt_auth,
    response={200: BookingOut, 409: dict},
)
def konfirmasi_booking(request, booking_id: int):
    require_pengelola(request.auth)
    booking = get_object_or_404(BookingSurvei, pk=booking_id)
    if booking.status != BookingSurvei.Status.MENUNGGU:
        return 409, {"detail": "Booking sudah diproses"}
    if not booking.masih_bisa_dikonfirmasi():
        return 409, {"detail": "Batas konfirmasi 24 jam sudah lewat"}
    booking.status = BookingSurvei.Status.DIKONFIRMASI
    booking.dikonfirmasi_pada = timezone.now()
    booking.save(update_fields=["status", "dikonfirmasi_pada"])
    return 200, booking_to_dict(booking)


@router.patch(
    "/booking/{booking_id}/tolak",
    auth=jwt_auth,
    response={200: BookingOut, 409: dict},
)
def tolak_booking(request, booking_id: int):
    require_pengelola(request.auth)
    booking = get_object_or_404(BookingSurvei, pk=booking_id)
    if booking.status != BookingSurvei.Status.MENUNGGU:
        return 409, {"detail": "Booking sudah diproses"}
    booking.status = BookingSurvei.Status.DITOLAK
    booking.save(update_fields=["status"])
    return 200, booking_to_dict(booking)


@router.get("/{kamar_id}", response=KamarOut)
def detail_kamar_api(request, kamar_id: int):
    key = cache_utils.DETAIL_KAMAR_KEY.format(kamar_id=kamar_id)
    cached = cache.get(key)
    if cached is not None:
        return cached
    kamar = get_object_or_404(Kamar, pk=kamar_id)
    data = kamar_to_dict(kamar)
    cache.set(key, data, cache_utils.TTL_DETAIL_KAMAR)
    return data


api.add_router("/kamar/", router)
