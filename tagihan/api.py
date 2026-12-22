"""REST API tagihan dan pembayaran.

GET  /api/tagihan/                 : daftar tagihan, milik sendiri
                                      atau semua untuk pengelola.
GET  /api/tagihan/{id}             : detail satu tagihan.
POST /api/tagihan/{id}/bayar-manual : unggah bukti transfer atau
                                      QRIS, butuh JWT penghuni.
POST /api/tagihan/transaksi/{id}/verifikasi : pemilik atau penjaga
                                      menerima atau menolak bukti.
POST /api/tagihan/simulator/bayar  : mulai pembayaran simulator.
POST /api/tagihan/simulator/webhook : notifikasi simulator, diperiksa
                                      tanda tangan HMAC-SHA512.
GET  /api/tagihan/notifikasi       : notifikasi milik pengguna.
"""

from django.shortcuts import get_object_or_404
from ninja import File, Form, Router, Schema
from ninja.errors import HttpError
from ninja.files import UploadedFile

from accounts.auth import jwt_auth
from accounts.permissions import (
    is_pengelola,
    is_penghuni_aktif,
    require_pengelola,
)
from tagihan import pembayaran_manual, simulator_gateway
from tagihan.models import (
    Notifikasi,
    Tagihan,
    TransaksiPembayaran,
)

router = Router(tags=["Tagihan"])


class TagihanOut(Schema):
    id: int
    penghuni: str
    kamar_nomor: str
    periode: str
    jumlah: int
    jatuh_tempo: str
    status: str


class TransaksiOut(Schema):
    id: int
    order_id: str
    tagihan_id: int
    metode: str
    jumlah: int
    status: str
    referensi_eksternal: str = ""


class VerifikasiIn(Schema):
    diterima: bool
    alasan: str = ""


class SimulatorBayarIn(Schema):
    tagihan_id: int


class NotifikasiOut(Schema):
    id: int
    judul: str
    pesan: str
    jenis: str
    dibaca: bool
    created_at: str


def tagihan_to_dict(tagihan):
    return {
        "id": tagihan.id,
        "penghuni": tagihan.penghuni.username,
        "kamar_nomor": tagihan.kamar.nomor,
        "periode": tagihan.periode,
        "jumlah": tagihan.jumlah,
        "jatuh_tempo": tagihan.jatuh_tempo.isoformat(),
        "status": tagihan.status,
    }


def transaksi_to_dict(transaksi):
    return {
        "id": transaksi.id,
        "order_id": transaksi.order_id,
        "tagihan_id": transaksi.tagihan_id,
        "metode": transaksi.metode,
        "jumlah": transaksi.jumlah,
        "status": transaksi.status,
        "referensi_eksternal": transaksi.referensi_eksternal,
    }


def _tagihan_untuk(user, tagihan_id):
    tagihan = get_object_or_404(Tagihan, pk=tagihan_id)
    if is_pengelola(user):
        return tagihan
    if tagihan.penghuni_id != user.pk:
        raise HttpError(403, "Forbidden")
    return tagihan


@router.get("/", auth=jwt_auth, response=list[TagihanOut])
def daftar_tagihan(request):
    user = request.auth
    if is_pengelola(user):
        daftar = Tagihan.objects.select_related(
            "penghuni", "kamar"
        ).all()
    else:
        daftar = Tagihan.objects.select_related(
            "penghuni", "kamar"
        ).filter(penghuni=user)
    return [tagihan_to_dict(t) for t in daftar]


@router.get("/{tagihan_id}", auth=jwt_auth, response=TagihanOut)
def detail_tagihan(request, tagihan_id: int):
    return tagihan_to_dict(_tagihan_untuk(request.auth, tagihan_id))


@router.post(
    "/{tagihan_id}/bayar-manual",
    auth=jwt_auth,
    response={201: TransaksiOut, 403: dict, 409: dict},
)
def bayar_manual(
    request,
    tagihan_id: int,
    metode: str = Form(...),
    bukti: UploadedFile = File(...),
):
    if not is_penghuni_aktif(request.auth) and not is_pengelola(request.auth):
        return 403, {"detail": "Hanya penghuni aktif yang boleh membayar"}
    tagihan = _tagihan_untuk(request.auth, tagihan_id)
    if metode not in (
        TransaksiPembayaran.Metode.MANUAL_TRANSFER,
        TransaksiPembayaran.Metode.MANUAL_QRIS,
    ):
        return 409, {"detail": "Metode harus MANUAL_TRANSFER atau MANUAL_QRIS"}
    if tagihan.status == Tagihan.Status.LUNAS:
        return 409, {"detail": "Tagihan sudah lunas"}
    if tagihan.status == Tagihan.Status.MENUNGGU_VERIFIKASI:
        return 409, {"detail": "Tagihan sedang menunggu verifikasi"}
    if tagihan.status == Tagihan.Status.MENUNGGU_VERIFIKASI:
        return 409, {"detail": "Tagihan sedang menunggu verifikasi"}
    transaksi = pembayaran_manual.ajukan_bayar_manual(
        tagihan, metode, bukti
    )
    return 201, transaksi_to_dict(transaksi)


@router.post(
    "/transaksi/{transaksi_id}/verifikasi",
    auth=jwt_auth,
    response={200: TransaksiOut, 403: dict, 409: dict},
)
def verifikasi_transaksi(
    request, transaksi_id: int, payload: VerifikasiIn
):
    require_pengelola(request.auth)
    transaksi = get_object_or_404(
        TransaksiPembayaran, pk=transaksi_id
    )
    if (
        transaksi.status
        != TransaksiPembayaran.Status.MENUNGGU_VERIFIKASI
    ):
        return 409, {"detail": "Transaksi sudah diproses"}
    if transaksi.metode == TransaksiPembayaran.Metode.SIMULATOR:
        return 409, {
            "detail": "Pembayaran simulator hanya berubah lewat webhook"
        }
    pembayaran_manual.verifikasi_bayar_manual(
        transaksi, payload.diterima, request.auth, payload.alasan
    )
    return 200, transaksi_to_dict(transaksi)


@router.post(
    "/simulator/bayar",
    auth=jwt_auth,
    response={201: TransaksiOut, 403: dict, 409: dict},
)
def simulator_bayar_api(request, payload: SimulatorBayarIn):
    if not is_penghuni_aktif(request.auth) and not is_pengelola(request.auth):
        return 403, {"detail": "Hanya penghuni aktif yang boleh membayar"}
    tagihan = _tagihan_untuk(request.auth, payload.tagihan_id)
    if tagihan.status == Tagihan.Status.LUNAS:
        return 409, {"detail": "Tagihan sudah lunas"}
    if tagihan.status == Tagihan.Status.MENUNGGU_VERIFIKASI:
        return 409, {"detail": "Tagihan sedang menunggu verifikasi"}
    transaksi = simulator_gateway.buat_pembayaran_simulator(tagihan)
    return 201, transaksi_to_dict(transaksi)


@router.post("/simulator/webhook", response={200: dict, 400: dict, 403: dict, 404: dict})
def simulator_webhook(request):
    tanda_tangan = request.headers.get(
        simulator_gateway.HEADER_TANDA_TANGAN, ""
    )
    kode, isi = simulator_gateway.proses_notifikasi(
        request.body, tanda_tangan
    )
    return kode, isi


@router.get("/notifikasi", auth=jwt_auth, response=list[NotifikasiOut])
def daftar_notifikasi(request):
    daftar = Notifikasi.objects.filter(penerima=request.auth)
    return [
        {
            "id": n.id,
            "judul": n.judul,
            "pesan": n.pesan,
            "jenis": n.jenis,
            "dibaca": n.dibaca,
            "created_at": n.created_at.isoformat(),
        }
        for n in daftar
    ]
