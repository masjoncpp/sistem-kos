# Sistem Informasi Pengelolaan Rumah Kos

Aplikasi web untuk mengelola Kost Bapak Sugiono di Kota Semarang. Satu kos, sepuluh kamar, tarif Rp550.000 per bulan. Penghuni membayar awal tiga bulan sebesar Rp1.650.000, selanjutnya bulanan. Aplikasi ini adalah proyek akhir mata kuliah Pemrograman Sisi Server, dikerjakan individu oleh M. Jottie Ramadhan Putu Sigit, NIM A11.2024.16048, Teknik Informatika, Universitas Dian Nuswantoro.

## Fitur utama

- Katalog kamar publik dengan cache Redis dan halaman detail kamar
- Booking survei kamar dengan konfirmasi paling lambat 24 jam
- Tagihan otomatis dan pengingat jatuh tempo H-3, H-1, H, dan H+1
- Pembayaran manual dengan bukti transfer dan verifikasi pemilik
- Simulator gateway lokal pengganti Midtrans, lengkap dengan webhook bertanda tangan HMAC-SHA512
- Tiket aduan fasilitas dengan SLA per prioritas
- Dashboard pemilik dengan grafik pemasukan dan rekap PDF atau CSV
- Autentikasi JWT untuk REST API dan session auth untuk halaman web

## Tech stack

- Python 3.12, Django 5.2, dan Django Ninja untuk REST API
- PostgreSQL 17 dan Redis 7 di Docker Compose
- Celery dan Celery Beat untuk tagihan dan pengingat terjadwal
- Django templates dan Tailwind CSS v4 dalam satu codebase
- Chart.js untuk grafik dashboard
- ReportLab untuk ekspor PDF
- Font Awesome Jelly untuk ikon dan Nunito, Plus Jakarta Sans, Inter untuk font

## Cara menjalankan dengan Docker

Salin `.env.example` menjadi `.env` lalu isi nilai yang sebenarnya. Buat JWT_SECRET yang panjang dan acak dengan perintah berikut.

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Jalankan perintah berikut dari folder proyek.

```bash
docker compose up -d --build
docker compose exec app python manage.py migrate
docker compose exec app python manage.py seed_kos
```

Buka `http://localhost:8000` untuk katalog dan `http://localhost:8000/api/docs` untuk dokumentasi API.

## Cara menjalankan tanpa Docker

Pasang dependensi ke virtual environment, salin `.env.example` menjadi `.env`, lalu isi `DB_HOST` dengan `127.0.0.1` dan jalankan PostgreSQL serta Redis di mesin lokal. Setelah itu jalankan perintah berikut.

```bash
python manage.py migrate
python manage.py seed_kos
python manage.py runserver
```

Perintah Celery dijalankan terpisah bila ingin memakai penjadwalan otomatis.

```bash
celery -A config worker --loglevel=info
celery -A config beat --loglevel=info
```

Bila Celery tidak dijalankan, pakai management command sebagai gantinya.

```bash
python manage.py buat_tagihan
python manage.py kirim_pengingat
```

## Akun demo dari seed_kos

| Nama pengguna | Kata sandi | Peran |
| --- | --- | --- |
| pemilik | pemilik123 | PEMILIK |
| penjaga | penjaga123 | PENJAGA |
| budi | budi123 | PENGHUNI |

Budi menghuni Kamar 01. Dua tagihan contoh dibuat untuk Budi, satu Lunas periode 2026-11 dan satu Menunggu periode 2026-12.

## Pembayaran tanpa Midtrans

Proyek ini sengaja tidak memakai Midtrans. Ada dua jalur pembayaran.

- Manual. Penghuni memilih Transfer Bank atau QRIS statis, membayar lewat bank atau e-wallet apa pun, lalu mengunggah foto bukti transfer. Pemilik atau penjaga menerima atau menolak bukti itu.
- Simulator gateway. Penghuni menekan Bayar Sekarang lalu diarahkan ke halaman simulasi yang meniru halaman pembayaran. Setelah memilih Berhasil atau Gagal, simulator mengirim notifikasi bertanda tangan HMAC-SHA512 ke webhook. Webhook memeriksa tanda tangan, order id, dan jumlah, lalu menerapkan idempotency supaya notifikasi yang sama tidak diproses dua kali. Status Lunas hanya berubah lewat webhook yang terverifikasi.

## Pengujian

Jalankan test Django dengan pengaturan test lokal.

```bash
python manage.py test --settings=config.test_settings
```

Jalankan cek manual API dengan server menyala.

```bash
bash test_api_manual.sh
```

Test end to end Playwright ada di `tests/e2e/test_katalog.py`. Pasang dulu dependensi pengembangan.

```bash
pip install -r requirements-dev.txt
playwright install chromium
pytest tests/e2e/test_katalog.py
```

## Catatan ikon Font Awesome Jelly

Ikon Jelly hanya tersedia di paket Pro+ Font Awesome yang berbayar. File `templates/base.html` memuat kit placeholder `https://kit.fontawesome.com/XXXX.js`. Ganti XXXX dengan kit Pro+ milikmu supaya ikon tampil. Tanpa kit Pro+, ikon tidak tampil, tetapi nama ikonnya sama dengan Font Awesome Free sehingga tinggal ganti kit-nya tanpa mengubah template. Jangan menganggap Jelly gratis.

## Catatan Tailwind CSS

File `static/css/output.css` sudah dibangun dengan Tailwind CLI v4.1.12 dari `static/css/input.css`. Bila mengubah token atau class Tailwind, bangun ulang dengan perintah berikut.

```bash
tailwindcss -i static/css/input.css -o static/css/output.css --minify
```

## Catatan ekspor PDF

Rekap PDF memakai ReportLab. Bila ReportLab tidak terpasang, unduh rekap CSV di `/laporan/rekap.csv` sebagai gantinya.
