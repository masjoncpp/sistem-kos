# PROMPT ANTIGRAVITY — GANTI IKON KE LUCIDE

> Keputusan ikon berubah: Font Awesome Jelly DIBATALKAN karena hanya ada di
> paket Pro+ (berbayar). Penggantinya Lucide, gratis dengan lisensi ISC.
> Situs react-icons yang dikirim Sigit hanya dipakai untuk MEMILIH nama ikon.
> react-icons sendiri adalah pustaka React dan TIDAK bisa dipakai langsung di
> template Django. Ikon Lucide yang dipakai di proyek ini dimuat lewat CDN
> Lucide vanilla (data-lucide + createIcons). Taruh file ini di folder `kos/`.

## 1. Teks prompt untuk ditempel ke Antigravity

Salin blok di bawah ini ke chat Antigravity:

```
Ganti semua ikon di proyek ini dari Font Awesome Jelly ke Lucide, sesuai
file PROMPT_GANTI_IKON_LUCIDE.md. Alasannya: Jelly hanya tersedia di paket
Pro+ (berbayar), sedangkan Lucide gratis.

Yang penting:
- react-icons adalah pustaka React dan tidak bisa dipakai di template
  Django. Pakai CDN Lucide vanilla: <script
  src="https://unpkg.com/lucide@VERSI/dist/umd/lucide.min.js"></script>
  lalu <i data-lucide="nama-ikon"></i> dan lucide.createIcons().
  Pin ke satu versi stabil yang bisa kamu verifikasi, jangan pakai @latest.
- Nama ikon di situs react-icons ditulis PascalCase (contoh LuHouse),
  ubah ke kebab-case untuk data-lucide (contoh house).
- Cari SEMUA pemakaian Font Awesome dengan grep sebelum mengganti, jangan
  hanya yang ada di tabel pemetaan. Tidak boleh ada sisa referensi
  fontawesome atau fa-jelly di template, static, maupun dokumen.
- Perbaikan kit .env dari pertanyaan sebelumnya sudah TIDAK diperlukan
  lagi: hapus saja script kit Font Awesome dari base.html.
- Jangan ubah keputusan lain (tema warna, font, tanpa Midtrans, alur
  pembayaran manual dan simulator).
- Setelah selesai, jalankan check, test, dan skrip manual, lalu buktikan
  dengan /browser bahwa semua ikon tampil dan tidak ada console error.
```

## 2. Langkah kerja

1. Cari semua referensi Font Awesome di proyek:
   `grep -rn "fontawesome\|fa-jelly\|fa-" templates/ static/ --include="*.html" --include="*.css" --include="*.js"`.
2. Di `templates/base.html`: hapus script kit Font Awesome dan komentar
   kit Pro+ beserta baris XXXX. Tambahkan script CDN Lucide (versi
   terpin) sebelum `</body>`, lalu panggil `lucide.createIcons()`.
   Biarkan script Chart.js apa adanya.
3. Ganti setiap `<i class="fa-jelly fa-regular fa-NAMA">` menjadi
   `<i data-lucide="nama-lucide"></i>`, dengan tetap mempertahankan
   class Tailwind untuk ukuran dan warna yang sudah ada.
4. Perbarui dokumen: `PANDUAN_DESAIN.md` (daftar ikon baru),
   `PRD.md` (keputusan ikon), `AGENTS.md` (hapus instruksi kit Pro+ dan
   variabel .env untuk kit). Hapus juga variabel kit dari `.env.example`
   bila sudah ditambahkan di langkah sebelumnya.
5. Verifikasi:
   - `python manage.py test --settings=config.test_settings`
     (48 test harus lolos).
   - `test_api_manual.sh` (11 cek harus lolos).
   - `grep -rn "fontawesome\|fa-jelly\|kit.fontawesome" .` harus kosong
     (kecuali file prompt ini dan catatan perubahan di PRD).
   - `/browser`: buka halaman utama, katalog, detail kamar, dashboard,
     tagihan, dan tiket. Pastikan semua ikon tampil dan tidak ada
     console error. Ambil screenshot tiap halaman.

## 3. Daftar ikon final (terverifikasi, 18 ikon)

Daftar ini dibuat dari isi template starter code yang sebenarnya
(diperiksa langsung dari file-nya) dan setiap nama sudah diperiksa
keberadaannya di paket lucide-static 1.94.0. Jangan memakai nama di
luar daftar ini tanpa memeriksa dulu di https://lucide.dev/icons.

### 3a. Pengganti langsung (8 ikon Font Awesome yang sudah ada di template)

| Dipakai untuk | Font Awesome | Lucide (data-lucide) |
|---|---|---|
| Navigasi Katalog Kamar, empty state katalog | fa-house | home |
| Navigasi Tagihan, KPI Tagihan Menunggu, empty state tagihan | fa-receipt | receipt |
| Navigasi Tiket Aduan, KPI Tiket Open, empty state tiket | fa-ticket | ticket |
| Gambar pengganti foto kamar, KPI Kamar Terisi | fa-bed | bed-double |
| Tombol Ajukan Survei | fa-calendar-check | calendar-check |
| KPI Pemasukan Lunas | fa-wallet | wallet |
| Navigasi Dashboard | fa-chart-simple | chart-column |
| Navigasi Dokumentasi API | fa-book | book |

### 3b. Ikon baru untuk tombol yang belum punya ikon (10 ikon)

| Dipakai untuk | Lucide (data-lucide) |
|---|---|
| Tombol Bayar Sekarang | banknote |
| Tombol Keluar | log-out |
| Tautan Masuk | log-in |
| Tombol Lihat Detail, Lihat Tagihan | eye |
| Tautan Kembali ke Katalog | arrow-left |
| Tombol Unduh CSV, Unduh PDF | download |
| Tombol Simulasikan Berhasil, Terima verifikasi | check |
| Tombol Simulasikan Gagal, Tolak verifikasi | x |
| Tombol Unggah bukti transfer | upload |
| Tombol Buat Tiket | plus |

### 3c. Cadangan untuk fase berikutnya (bukan bagian dari pergantian ini)

bell (notifikasi), users (penghuni), search (cari kamar), settings
(pengaturan), clock (SLA), shield-check (verifikasi), wrench
(perbaikan), triangle-alert (peringatan). Pakai hanya bila fasenya
membutuhkan, dan tetap periksa dulu namanya di lucide.dev/icons.

## 4. Format laporan

1. Daftar file yang diubah.
2. Hasil `manage.py check`, `manage.py test`, dan `test_api_manual.sh`.
3. Hasil grep akhir (harus kosong dari referensi Font Awesome).
4. Hasil `/browser` tiap halaman beserta screenshot.
5. Ikon yang tidak ketemu padanannya, bila ada, dan pengganti yang dipilih.
