# Dokumentasi API Sistem Informasi Kos

REST API memakai Django Ninja. Dokumentasi interaktif ada di `/api/docs` saat server menyala. Semua endpoint yang memakai JWT memakai header `Authorization: Bearer <token>`.

## Autentikasi

| Endpoint | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| /api/auth/login | POST | Publik | Kirim username dan password, terima access_token |
| /api/auth/me | GET | JWT | Identitas pengguna dari token |

Contoh login.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "budi", "password": "budi123"}'
```

## Kamar dan booking survei

| Endpoint | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| /api/kamar/ | GET | Publik | Daftar kamar, cache 300 detik. Query opsional: `status` (`Kosong`/`Terisi`), `fasilitas` (kata kunci, contoh `WiFi`), `harga_min`, `harga_maks` |
| /api/kamar/{id} | GET | Publik | Detail kamar, cache 300 detik |
| /api/kamar/booking | POST | JWT | Ajukan survei, kamar harus Kosong |
| /api/kamar/booking | GET | JWT | Milik sendiri, pengelola melihat semua |
| /api/kamar/booking/{id}/konfirmasi | PATCH | PEMILIK atau PENJAGA | Paling lambat 24 jam sejak dibuat |
| /api/kamar/booking/{id}/tolak | PATCH | PEMILIK atau PENJAGA | Menolak booking yang masih Menunggu |

Contoh filter katalog kamar.

```bash
curl "http://127.0.0.1:8000/api/kamar/?status=Kosong&fasilitas=WiFi&harga_min=0&harga_maks=550000"
```

Halaman web katalog dan booking survei (session auth + CSRF):

| Route Web | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| `/` dan `/katalog/` | GET | Publik | Katalog kamar dengan filter `status`, `fasilitas`, `harga_min`, `harga_maks` |
| `/kamar/{id}/` | GET | Publik | Detail kamar dan form Ajukan Survei |
| `/kamar/{id}/booking/` | POST | Login web | Ajukan survei kamar kosong dari web |
| `/booking/` | GET | Login web | Daftar booking milik sendiri, pengelola melihat semua |
| `/booking/{id}/konfirmasi/` | POST | PEMILIK atau PENJAGA | Konfirmasi booking maksimal 24 jam sejak dibuat |
| `/booking/{id}/tolak/` | POST | PEMILIK atau PENJAGA | Tolak booking yang masih Menunggu |

## Tagihan dan pembayaran

| Endpoint | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| /api/tagihan/ | GET | JWT | Milik sendiri, pengelola melihat semua |
| /api/tagihan/{id} | GET | JWT | Milik sendiri atau pengelola |
| /api/tagihan/{id}/bayar-manual | POST | JWT penghuni | Unggah bukti, metode MANUAL_TRANSFER atau MANUAL_QRIS |
| /api/tagihan/transaksi/{id}/verifikasi | POST | PEMILIK atau PENJAGA | Terima atau tolak bukti manual |
| /api/tagihan/simulator/bayar | POST | JWT penghuni | Buat transaksi simulator |
| /api/tagihan/simulator/webhook | POST | Publik dengan tanda tangan | Notifikasi simulator, HMAC-SHA512 |
| /api/tagihan/notifikasi | GET | JWT | Notifikasi milik pengguna |

Contoh bayar manual.

```bash
curl -X POST http://127.0.0.1:8000/api/tagihan/2/bayar-manual \
  -H "Authorization: Bearer <token>" \
  -F "metode=MANUAL_TRANSFER" \
  -F "bukti=@bukti.jpg;type=image/jpeg"
```

Contoh webhook simulator. Tanda tangan dihitung dengan HMAC-SHA512 atas isi body mentah memakai SIMULATOR_HMAC_SECRET, lalu dikirim di header `X-Simulator-Signature` dengan awalan `sha512=`.

```bash
curl -X POST http://127.0.0.1:8000/api/tagihan/simulator/webhook \
  -H "Content-Type: application/json" \
  -H "X-Simulator-Signature: sha512=<tanda-tangan>" \
  -d '{"order_id": "KOS-ABC123", "status": "settlement", "transaction_id": "SIM-XYZ"}'
```

Halaman web tagihan dan pembayaran (session auth + CSRF):

| Route Web | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| `/tagihan/` | GET | Login web | Daftar tagihan, riwayat transaksi, verifikasi manual, dan notifikasi |
| `/tagihan/{id}/bayar-manual/` | POST | Penghuni aktif | Unggah bukti transfer / QRIS dari web |
| `/tagihan/{id}/simulator/` | POST | Penghuni aktif | Mulai sesi simulator gateway lokal |
| `/tagihan/transaksi/{id}/verifikasi/` | POST | PEMILIK atau PENJAGA | Terima atau tolak bukti bayar manual |

## Tiket aduan

| Endpoint | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| /api/tiket/ | POST | JWT penghuni aktif | Hanya penghuni aktif yang boleh membuat (mengembalikan `sla_respons_jam` dan `sla_selesai_jam`) |
| /api/tiket/ | GET | JWT | Milik sendiri, pengelola melihat semua |
| /api/tiket/{id} | GET | JWT | Milik sendiri atau pengelola |
| /api/tiket/{id} | PATCH | PEMILIK atau PENJAGA | Ubah status Open, In Progress, atau Closed |
| /api/tiket/{id}/tindak-lanjut | POST | PEMILIK atau PENJAGA | Tulis catatan penanganan |

Halaman web tiket aduan (session auth + CSRF):

| Route Web | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| `/tiket/` | GET | Login web | Daftar tiket, batas SLA, tindak lanjut, dan notifikasi tiket |
| `/tiket/buat/` | POST | Penghuni aktif | Buat tiket baru dengan prioritas Tinggi/Sedang/Rendah |
| `/tiket/{id}/status/` | POST | PEMILIK atau PENJAGA | Ubah status Open, In Progress, atau Closed |
| `/tiket/{id}/tindak-lanjut/` | POST | PEMILIK atau PENJAGA | Tambah catatan tindak lanjut |

## Laporan

| Endpoint | Metode | Akses | Keterangan |
| --- | --- | --- | --- |
| /api/laporan/rekap/ | GET | PEMILIK atau PENJAGA | Rekap JSON untuk dashboard. Query opsional: `periode` (`YYYY-MM`) |
| /laporan/rekap/ | GET | PEMILIK atau PENJAGA | Halaman web rekap bulanan per periode, butuh login web |
| /laporan/rekap.pdf | GET | PEMILIK atau PENJAGA | Unduh rekap PDF ReportLab (query opsional `periode=YYYY-MM`), butuh login web |
| /laporan/rekap.csv | GET | PEMILIK atau PENJAGA | Unduh rekap CSV (query opsional `periode=YYYY-MM`), butuh login web |

## Kode status yang dipakai

- 200 untuk baca dan ubah yang berhasil
- 201 untuk buat data baru yang berhasil
- 401 untuk tanpa token atau token tidak valid
- 403 untuk token valid tetapi peran tidak cukup
- 404 untuk data tidak ditemukan
- 409 untuk konflik, contoh kamar sudah terisi atau tagihan sudah lunas
