# PROMPT ANTIGRAVITY — SISTEM INFORMASI RUMAH KOS

> File ini berisi prompt yang ditempel ke Antigravity. Bagian 1 adalah teks
> yang disalin ke chat agen. Bagian 2 sampai 4 adalah panduan fase yang dibaca
> agen dari file ini. Taruh file ini di folder `kos/` supaya agen bisa
> membacanya bersama PRD.md dan AGENTS.md.

## 1. Teks prompt untuk ditempel ke Antigravity

Salin blok di bawah ini ke chat Antigravity:

```
Baca PRD.md, AGENTS.md, PANDUAN_DESAIN.md, dan DOKUMENTASI_API.md di repo
ini sampai selesai, lalu kerjakan Fase 1 dari file PROMPT_ANTIGRAVITY_KOS.md:
verifikasi dan jalankan starter code sampai semua halaman dan test lolos.

Aturan kerja:
- Kerjakan satu fase dalam satu waktu, jangan loncat ke fase lain.
- Jangan mengubah keputusan yang sudah dikunci di PRD (tech stack, tema
  warna, font, ikon, tanpa Midtrans) tanpa bertanya dulu.
- Jangan mengarang data, nama, atau angka. Pakai data seed yang ada.
- Setiap selesai satu langkah, jalankan check dan test, lalu buktikan
  dengan /browser (buka halaman terkait, periksa console error, dan
  ambil screenshot).
- Jangan push langsung ke main. Kerjakan di branch, lalu buat Pull Request.
- Kalau ada yang tidak tertulis di PRD, tanya dulu, jangan ditebak.

Laporkan hasilnya dengan format di Bagian 4 file ini.
```

## 2. Konteks proyek

- Proyek: Sistem Informasi Pengelolaan Rumah Kos Berbasis Web.
- Studi kasus: Kost Bapak Sugiono, 10 kamar, tarif Rp550.000 per bulan,
  bayar awal 3 bulan (Rp1.650.000) lalu bulanan.
- Proyek individu (Sigit sendiri), bukan kelompok.
- Starter code sudah ada di folder `kos/`: Django 5.2, Django Ninja,
  PostgreSQL, Redis, Celery dan Beat, Tailwind CSS, Chart.js.
- Pembayaran TANPA Midtrans. Dua jalur: manual (upload bukti transfer,
  verifikasi pemilik atau penjaga) dan simulator gateway lokal (halaman
  simulasi, webhook HMAC-SHA512, idempotency).
- Tema: teal #0D9488, teal gelap #0F766E, amber #F59E0B.
- Font: Nunito untuk judul besar, Plus Jakarta Sans untuk judul UI,
  Inter untuk isi.
- Ikon: Lucide (gratis, lisensi ISC, dimuat lewat CDN UMD terpin di base.html).
- Akun demo (dari seed_kos): pemilik/pemilik123 (PEMILIK),
  penjaga/penjaga123 (PENJAGA), budi/budi123 (PENGHUNI, Kamar 01).
- Server lokal: http://localhost:8000, API docs: /api/docs.

## 3. Daftar fase (kerjakan satu per satu, sesuai perintah)

### Fase 1 — Verifikasi dan jalankan starter code (kerjakan sekarang)

1. Salin `.env.example` menjadi `.env` dan isi nilai dummy lokal
   (DB_PASSWORD, SECRET_KEY, JWT_SECRET, SIMULATOR_HMAC_SECRET).
2. Jalankan `docker compose up -d --build`, lalu `migrate` dan `seed_kos`.
3. Buka halaman berikut dan pastikan semuanya 200 tanpa console error:
   halaman utama, `/katalog/`, `/dashboard/`, `/tagihan/`, `/tiket/`,
   dan `/api/docs`.
4. Jalankan `python manage.py test --settings=config.test_settings`.
   Semua 48 test harus lolos.
5. Jalankan `test_api_manual.sh`. Semua 11 cek harus lolos.
6. Bila ada error, perbaiki, lalu ulangi verifikasi sampai lolos.
7. Laporkan hasilnya dengan format Bagian 4.

### Fase 2 — Katalog dan booking survei

- Ganti foto kamar contoh dengan foto kamar asli (10 kamar).
- Lengkapi filter katalog (harga, fasilitas, status).
- Uji alur booking survei end to end: calon penghuni mengajukan survei,
  pemilik mengonfirmasi dalam 24 jam, status berubah.
- Buktikan dengan /browser dan screenshot tiap langkah.

### Fase 3 — Tagihan dan pembayaran

- Uji tagihan otomatis H-7 dan pengingat H-3/H-1/H/H+1.
- Uji pembayaran manual sampai Lunas: upload bukti, verifikasi Terima,
  dan verifikasi Tolak.
- Uji simulator gateway sampai Lunas: halaman simulasi, webhook dengan
  signature benar, signature salah harus ditolak, callback ganda tidak
  boleh membuat pembayaran dobel.
- Buktikan dengan /browser dan screenshot tiap langkah.

### Fase 4 — Tiket aduan dan SLA

- Uji pembuatan tiket hanya oleh penghuni aktif (BR-03).
- Uji SLA: Tinggi 2/24 jam, Sedang 8/72 jam, Rendah 24/168 jam.
- Uji tindak lanjut tiket dan perubahan status Open, In Progress, Closed.
- Buktikan dengan /browser dan screenshot tiap langkah.

### Fase 5 — Rekap, dashboard final, dan polish

- Uji rekap pemasukan dan okupansi, lalu ekspor PDF.
- Periksa dashboard pemilik di layar desktop dan ponsel.
- Periksa konsistensi warna, font, dan ikon di semua halaman.
- Jalankan seluruh test dan skrip manual sekali lagi dari awal.

## 4. Format laporan tiap fase

1. Apa yang diubah (daftar file).
2. Hasil `manage.py check` dan `manage.py test` (jumlah test dan status).
3. Hasil `/browser`: halaman yang dibuka, console error (atau tidak ada),
   dan screenshot.
4. Error yang ditemukan dan cara memperbaikinya.
5. Yang belum selesai atau butuh keputusan Sigit.
