"""Ekspor rekap bulanan ke PDF memakai ReportLab.

Isi PDF disusun dari kamus data yang sama persis dengan halaman
rekap bulanan (/laporan/rekap/), mencakup pemasukan Lunas per
metode bayar, ringkasan tagihan, okupansi kamar, dan ringkasan
tiket termasuk tiket yang melewati SLA.
"""

from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

from laporan.templatetags.format_id import format_persen, format_rupiah

WARNA_TEAL = HexColor("#0D9488")
WARNA_TINTA = HexColor("#0F172A")
WARNA_SEKUNDER = HexColor("#64748B")
WARNA_GARIS = HexColor("#CBD5E1")
WARNA_MERAH = HexColor("#DC2626")


def _cek_halaman(halaman, y, tinggi):
    if y < 2.5 * cm:
        halaman.showPage()
        halaman.setFont("Helvetica", 10)
        halaman.setFillColor(WARNA_TINTA)
        return tinggi - 2.5 * cm
    return y


def _tulis_judul_bagian(halaman, y, tinggi, judul):
    y = _cek_halaman(halaman, y - 0.3 * cm, tinggi)
    halaman.setFillColor(WARNA_TEAL)
    halaman.setFont("Helvetica-Bold", 12)
    halaman.drawString(2 * cm, y, judul)
    y -= 0.25 * cm
    halaman.setStrokeColor(WARNA_GARIS)
    halaman.setLineWidth(0.6)
    halaman.line(2 * cm, y, A4[0] - 2 * cm, y)
    halaman.setFillColor(WARNA_TINTA)
    halaman.setFont("Helvetica", 10)
    return y - 0.55 * cm


def buat_pdf_rekap(data):
    buffer = BytesIO()
    halaman = canvas.Canvas(buffer, pagesize=A4, pageCompression=0)
    lebar, tinggi = A4

    # Header pita teal
    halaman.setFillColor(WARNA_TEAL)
    halaman.rect(0, tinggi - 2.8 * cm, lebar, 2.8 * cm, stroke=0, fill=1)
    halaman.setFillColor(HexColor("#FFFFFF"))
    halaman.setFont("Helvetica-Bold", 16)
    halaman.drawString(2 * cm, tinggi - 1.4 * cm, "Rekap Kost Bapak Sugiono")
    halaman.setFont("Helvetica", 10)
    periode_label = data.get("periode_label") or "Semua Periode"
    halaman.drawString(
        2 * cm,
        tinggi - 2.15 * cm,
        f"Periode: {periode_label}  |  Tanggal cetak: {data['tanggal']}",
    )

    y = tinggi - 3.8 * cm

    # 1. Pemasukan Tagihan Lunas
    y = _tulis_judul_bagian(
        halaman, y, tinggi, f"Pemasukan Tagihan Lunas ({periode_label})"
    )
    baris_pemasukan = [
        f"Total Pemasukan Lunas: {format_rupiah(data['pemasukan'])}",
        (
            f"Metode Manual (Transfer Bank / QRIS): "
            f"{format_rupiah(data['pemasukan_manual'])} "
            f"({data['transaksi_manual_lunas']} tagihan)"
        ),
        (
            f"Metode Simulator Gateway: "
            f"{format_rupiah(data['pemasukan_simulator'])} "
            f"({data['transaksi_simulator_lunas']} tagihan)"
        ),
    ]
    if data.get("pemasukan_lainnya", 0) > 0:
        baris_pemasukan.append(
            f"Lainnya (tanpa catatan transaksi): "
            f"{format_rupiah(data['pemasukan_lainnya'])}"
        )
    for teks in baris_pemasukan:
        y = _cek_halaman(halaman, y, tinggi)
        halaman.drawString(2 * cm, y, teks)
        y -= 0.6 * cm

    # 2. Ringkasan Tagihan
    y = _tulis_judul_bagian(
        halaman, y, tinggi, f"Ringkasan Tagihan ({periode_label})"
    )
    status_tagihan = data["tagihan_per_status"]
    baris_tagihan = [
        f"Lunas: {status_tagihan.get('Lunas', 0)}",
        f"Menunggu: {status_tagihan.get('Menunggu', 0)}",
        f"Menunggu Verifikasi: {status_tagihan.get('Menunggu Verifikasi', 0)}",
        f"Terlambat: {status_tagihan.get('Terlambat', 0)}",
        f"Total Tagihan: {data['tagihan_total']}",
    ]
    for teks in baris_tagihan:
        y = _cek_halaman(halaman, y, tinggi)
        halaman.drawString(2 * cm, y, teks)
        y -= 0.6 * cm

    # 3. Tingkat Okupansi Kamar
    y = _tulis_judul_bagian(halaman, y, tinggi, "Tingkat Okupansi Kamar")
    baris_okupansi = [
        f"Total Kamar: {data['total_kamar']}",
        (
            f"Kamar Terisi: {data['kamar_terisi']} kamar "
            f"({format_persen(data['okupansi_persen'])})"
        ),
        (
            f"Kamar Kosong: {data['kamar_kosong']} kamar "
            f"({format_persen(data['kosong_persen'])})"
        ),
    ]
    for teks in baris_okupansi:
        y = _cek_halaman(halaman, y, tinggi)
        halaman.drawString(2 * cm, y, teks)
        y -= 0.6 * cm

    # 4. Ringkasan Tiket Aduan
    y = _tulis_judul_bagian(
        halaman, y, tinggi, f"Ringkasan Tiket Aduan ({periode_label})"
    )
    tiket_status = data["tiket_per_status"]
    baris_tiket = [
        f"Open: {tiket_status.get('Open', 0)}",
        f"In Progress: {tiket_status.get('In Progress', 0)}",
        f"Closed: {tiket_status.get('Closed', 0)}",
    ]
    for teks in baris_tiket:
        y = _cek_halaman(halaman, y, tinggi)
        halaman.drawString(2 * cm, y, teks)
        y -= 0.6 * cm

    y = _cek_halaman(halaman, y, tinggi)
    if data["tiket_lewat_sla"] > 0:
        halaman.setFillColor(WARNA_MERAH)
        halaman.setFont("Helvetica-Bold", 10)
    halaman.drawString(2 * cm, y, f"Lewat SLA: {data['tiket_lewat_sla']}")
    halaman.setFillColor(WARNA_TINTA)
    halaman.setFont("Helvetica", 10)
    y -= 0.6 * cm

    # 5. Pemasukan per Bulan
    y = _tulis_judul_bagian(halaman, y, tinggi, "Pemasukan Lunas per Bulan")
    if data["pemasukan_bulanan"]:
        for row in data["pemasukan_bulanan"]:
            y = _cek_halaman(halaman, y, tinggi)
            halaman.drawString(
                2 * cm,
                y,
                f"{row['periode']}: {format_rupiah(row['total'])}",
            )
            y -= 0.6 * cm
    else:
        y = _cek_halaman(halaman, y, tinggi)
        halaman.setFillColor(WARNA_SEKUNDER)
        halaman.drawString(2 * cm, y, "Belum ada pemasukan lunas.")

    halaman.showPage()
    halaman.save()
    buffer.seek(0)
    return buffer.getvalue()
