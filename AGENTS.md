# AGENTS.md

Instruksi kerja untuk agen AI yang bekerja di repo ini. Baca file ini sebelum mengubah kode apa pun. PRD.md adalah sumber kebenaran produk, file ini mengatur cara kerja di repo.

## Perintah yang dipakai

Jalankan semua perintah dari folder proyek `kos/`.

```bash
docker compose up -d --build
docker compose exec app python manage.py migrate
docker compose exec app python manage.py seed_kos
docker compose exec app python manage.py test
bash test_api_manual.sh
```

Perintah Celery dan cadangan manual.

```bash
celery -A config worker --loglevel=info
celery -A config beat --loglevel=info
python manage.py buat_tagihan
python manage.py kirim_pengingat
```

Bangun ulang CSS Tailwind setelah mengubah token atau class.

```bash
tailwindcss -i static/css/input.css -o static/css/output.css --minify
```

## Struktur folder

- `config/` berisi settings, URL, dan tugas Celery
- `accounts/` berisi pengguna, JWT, dan RBAC
- `kamar/` berisi kamar, hunian, booking survei, dan cache katalog
- `tagihan/` berisi tagihan, pembayaran manual, simulator gateway, dan layanan terjadwal
- `tiket/` berisi tiket komplain, tindak lanjut, SLA, dan log insiden
- `laporan/` berisi dashboard pemilik dan ekspor PDF atau CSV
- `templates/` berisi halaman web Django
- `static/` berisi CSS Tailwind dan JavaScript grafik
- `tests/e2e/` berisi test browser Playwright Python

## Konvensi

- Model memakai nama Indonesia sesuai ERD, contoh Kamar, Tagihan, dan TiketKomplain
- API memakai Django Ninja dengan Router per aplikasi
- Kunci cache memakai nama logis tanpa awalan, awalan `kos` ditambahkan otomatis oleh KEY_PREFIX
- Invalidasi cache memakai `transaction.on_commit` dan `cache.delete_many`, jangan memakai `cache.clear`
- Status pembayaran hanya berubah lewat verifikasi manual atau webhook simulator, jangan diubah langsung
- Template memakai class Tailwind dari token di `static/css/input.css`

## Cara verifikasi sebelum bilang selesai

1. Jalankan `python manage.py check` dan pastikan bersih
2. Jalankan `python manage.py test` dan pastikan semua test lolos
3. Jalankan server dan buka katalog, dashboard pemilik, dan `/api/docs`
4. Untuk webhook simulator, buktikan tiga hal: tanda tangan benar membuat tagihan Lunas, tanda tangan salah ditolak 403, dan notifikasi ganda hanya diproses satu kali
5. Bila mengubah template, buka halamannya di browser dan periksa tampilannya

## Larangan

- Jangan push langsung ke branch `main`, perubahan lewat Pull Request
- Jangan memakai kunci asli di mana pun, semua rahasia hanya lewat `.env`
- Jangan mengubah keputusan terkunci di PRD.md tanpa bertanya dulu, termasuk tanpa Midtrans, tanpa WhatsApp Business API otomatis (pengecualian yang disetujui hanya tautan pesan `wa.me` di beranda bila nomor dikonfigurasi), tema teal dan amber, serta font dan ikon yang sudah dipilih
- Jangan mengarang data lapangan, nama, atau angka untuk placeholder
- Jangan mengubah status Lunas secara manual di kode atau di admin
- Jangan menghapus log insiden, log hanya boleh ditambah sesuai BR-05
- Jangan mengklaim selesai sebelum verifikasi di atas lolos
