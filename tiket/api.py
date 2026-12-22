"""REST API tiket komplain (proses 4.0, BR-03).

POST /api/tiket/                 : buat tiket, hanya penghuni aktif.
GET  /api/tiket/                 : daftar tiket, milik sendiri atau semua.
GET  /api/tiket/{id}             : detail satu tiket.
PATCH /api/tiket/{id}            : pemilik atau penjaga ubah status.
POST /api/tiket/{id}/tindak-lanjut : pemilik atau penjaga menulis
                                      catatan penanganan.
"""

from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja import Router, Schema
from ninja.errors import HttpError

from accounts.auth import jwt_auth
from accounts.permissions import (
    hunian_aktif,
    is_pengelola,
    require_pengelola,
)
from tagihan.models import Notifikasi
from tiket.models import (
    TRANSISI_STATUS_DIIZINKAN,
    TiketKomplain,
    TindakLanjut,
    beritahu_pengelola_tiket_baru,
)

router = Router(tags=["Tiket"])


class TiketIn(Schema):
    judul: str
    deskripsi: str
    prioritas: str = "Sedang"


class TiketOut(Schema):
    id: int
    nomor: str
    penghuni: str
    kamar_nomor: str
    judul: str
    deskripsi: str
    prioritas: str
    status: str
    sla_respons_jam: int
    sla_selesai_jam: int
    sla_deadline: str | None = None
    created_at: str


class TiketStatusIn(Schema):
    status: str


class TindakLanjutIn(Schema):
    pesan: str


class TindakLanjutOut(Schema):
    id: int
    tiket_nomor: str
    penulis: str
    pesan: str
    created_at: str


def tiket_to_dict(tiket):
    return {
        "id": tiket.id,
        "nomor": tiket.nomor,
        "penghuni": tiket.penghuni.username,
        "kamar_nomor": tiket.kamar.nomor,
        "judul": tiket.judul,
        "deskripsi": tiket.deskripsi,
        "prioritas": tiket.prioritas,
        "status": tiket.status,
        "sla_respons_jam": tiket.sla_respons_jam,
        "sla_selesai_jam": tiket.sla_selesai_jam,
        "sla_deadline": (
            tiket.sla_deadline.isoformat()
            if tiket.sla_deadline
            else None
        ),
        "created_at": tiket.created_at.isoformat(),
    }


@router.post("/", auth=jwt_auth, response={201: TiketOut, 403: dict})
def buat_tiket(request, payload: TiketIn):
    hunian = hunian_aktif(request.auth)
    if hunian is None:
        return 403, {
            "detail": "Hanya penghuni aktif yang boleh membuat tiket"
        }
    if payload.prioritas not in ("Tinggi", "Sedang", "Rendah"):
        return 403, {"detail": "Prioritas tidak dikenal"}
    tiket = TiketKomplain.objects.create(
        penghuni=request.auth,
        kamar=hunian.kamar,
        hunian=hunian,
        judul=payload.judul,
        deskripsi=payload.deskripsi,
        prioritas=payload.prioritas,
    )
    beritahu_pengelola_tiket_baru(tiket)
    return 201, tiket_to_dict(tiket)


@router.get("/", auth=jwt_auth, response=list[TiketOut])
def daftar_tiket(request):
    user = request.auth
    if is_pengelola(user):
        daftar = TiketKomplain.objects.select_related(
            "penghuni", "kamar"
        ).all()
    else:
        daftar = TiketKomplain.objects.select_related(
            "penghuni", "kamar"
        ).filter(penghuni=user)
    return [tiket_to_dict(t) for t in daftar]


@router.get("/{tiket_id}", auth=jwt_auth, response=TiketOut)
def detail_tiket(request, tiket_id: int):
    tiket = get_object_or_404(TiketKomplain, pk=tiket_id)
    user = request.auth
    if not is_pengelola(user) and tiket.penghuni_id != user.pk:
        raise HttpError(403, "Forbidden")
    return tiket_to_dict(tiket)


@router.patch(
    "/{tiket_id}", auth=jwt_auth, response={200: TiketOut, 409: dict}
)
def ubah_status_tiket(
    request, tiket_id: int, payload: TiketStatusIn
):
    require_pengelola(request.auth)
    tiket = get_object_or_404(TiketKomplain, pk=tiket_id)
    if payload.status not in ("Open", "In Progress", "Closed"):
        return 409, {"detail": "Status tidak dikenal"}
    if payload.status not in TRANSISI_STATUS_DIIZINKAN.get(tiket.status, ()):
        return 409, {
            "detail": (
                f"Transisi status dari {tiket.status} ke {payload.status} "
                "tidak diizinkan."
            )
        }
    tiket.status = payload.status
    tiket.ditutup_pada = (
        timezone.now() if payload.status == "Closed" else None
    )
    tiket.save(update_fields=["status", "ditutup_pada"])
    Notifikasi.objects.create(
        penerima=tiket.penghuni,
        judul=f"Status tiket {tiket.nomor} menjadi {tiket.status}",
        pesan=f"Tiket '{tiket.judul}' kini berstatus {tiket.status}.",
        jenis=Notifikasi.Jenis.TIKET,
    )
    return 200, tiket_to_dict(tiket)


@router.post(
    "/{tiket_id}/tindak-lanjut",
    auth=jwt_auth,
    response={201: TindakLanjutOut, 409: dict},
)
def tambah_tindak_lanjut(
    request, tiket_id: int, payload: TindakLanjutIn
):
    require_pengelola(request.auth)
    tiket = get_object_or_404(TiketKomplain, pk=tiket_id)
    if tiket.status == TiketKomplain.Status.CLOSED:
        return 409, {
            "detail": "Tiket sudah Closed dan tidak dapat ditambah tindak lanjut."
        }
    lanjut = TindakLanjut.objects.create(
        tiket=tiket, penulis=request.auth, pesan=payload.pesan
    )
    Notifikasi.objects.create(
        penerima=tiket.penghuni,
        judul=f"Tindak lanjut tiket {tiket.nomor}",
        pesan=lanjut.pesan,
        jenis=Notifikasi.Jenis.TIKET,
    )
    return 201, {
        "id": lanjut.id,
        "tiket_nomor": tiket.nomor,
        "penulis": lanjut.penulis.username,
        "pesan": lanjut.pesan,
        "created_at": lanjut.created_at.isoformat(),
    }
