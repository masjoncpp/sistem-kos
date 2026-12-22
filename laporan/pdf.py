"""Ekspor rekap ke PDF memakai ReportLab.

ReportLab dipilih karena sudah tersedia dan tidak butuh
dependensi sistem tambahan. Bila ReportLab tidak terpasang,
fungsi ini mengangkat ImportError supaya pemanggil bisa
memakai CSV sebagai cadangan.
"""

from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas


def buat_pdf_rekap(data):
    buffer = BytesIO()
    halaman = canvas.Canvas(buffer, pagesize=A4)
    lebar, tinggi = A4
    y = tinggi - 3 * cm
    halaman.setFont("Helvetica-Bold", 16)
    halaman.drawString(2 * cm, y, "Rekap Kost Bapak Sugiono")
    y -= 1 * cm
    halaman.setFont("Helvetica", 11)
    halaman.drawString(2 * cm, y, f"Tanggal: {data['tanggal']}")
    y -= 1.5 * cm
    baris = [
        f"Total kamar: {data['total_kamar']}",
        f"Kamar terisi: {data['kamar_terisi']}",
        f"Kamar kosong: {data['kamar_kosong']}",
        f"Pemasukan lunas: Rp{data['pemasukan']:,}",
        f"Tagihan menunggu: {data['tagihan_menunggu']}",
    ]
    for teks in baris:
        halaman.drawString(2 * cm, y, teks)
        y -= 0.8 * cm
    y -= 0.5 * cm
    halaman.setFont("Helvetica-Bold", 12)
    halaman.drawString(2 * cm, y, "Tiket per status")
    y -= 0.8 * cm
    halaman.setFont("Helvetica", 11)
    for status, jumlah in sorted(data["tiket_per_status"].items()):
        halaman.drawString(2 * cm, y, f"{status}: {jumlah}")
        y -= 0.8 * cm
    y -= 0.5 * cm
    halaman.setFont("Helvetica-Bold", 12)
    halaman.drawString(2 * cm, y, "Pemasukan per bulan")
    y -= 0.8 * cm
    halaman.setFont("Helvetica", 11)
    for row in data["pemasukan_bulanan"]:
        halaman.drawString(
            2 * cm, y, f"{row['periode']}: Rp{row['total']:,}"
        )
        y -= 0.8 * cm
    halaman.showPage()
    halaman.save()
    buffer.seek(0)
    return buffer.getvalue()
