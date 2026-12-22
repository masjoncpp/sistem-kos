# Panduan Desain Kost Bapak Sugiono

Panduan ini mengunci tampilan Sistem Informasi Pengelolaan Rumah Kos supaya semua halaman konsisten. Referensi utama adalah dashboard Nexora CRM untuk dashboard pemilik, grid Room Daddy untuk katalog, dan alur Homely untuk katalog di ponsel.

## Palet warna

| Nama | Kode hex | Pemakaian |
| --- | --- | --- |
| Teal primer | #0D9488 | Tombol utama, tautan, dan aksen |
| Teal gelap | #0F766E | Sidebar dan footer |
| Amber | #F59E0B | Aksi utama, yaitu Booking Survei dan Bayar Sekarang |
| Latar | #F8FAFC | Latar halaman |
| Kartu | #FFFFFF | Kartu, tabel, dan panel |
| Teks utama | #0F172A | Judul dan isi penting |
| Teks sekunder | #64748B | Keterangan dan label kecil |

Token Tailwind ada di `static/css/input.css` dengan nama `primary`, `primary-dark`, `accent`, `bg`, `ink`, `muted`, `lunas`, `menunggu`, `terlambat`, dan `rendah`.

## Warna status

| Status | Warna | Kode hex |
| --- | --- | --- |
| Lunas | Hijau | #16A34A |
| Menunggu | Amber | #D97706 |
| Menunggu Verifikasi | Amber | #D97706 |
| Terlambat | Merah | #DC2626 |
| Ditolak atau Gagal | Merah | #DC2626 |

## Prioritas tiket

| Prioritas | Warna | Kode hex |
| --- | --- | --- |
| Tinggi | Merah | #DC2626 |
| Sedang | Amber | #D97706 |
| Rendah | Biru | #2563EB |

## Font

| Token Tailwind | Font & bobot | Peran |
| --- | --- | --- |
| `font-judul` | Plus Jakarta Sans, tebal 700 dan 800 (fallback: Nunito) | Judul hero, judul halaman, dan judul kartu |
| `font-ui` | Plus Jakarta Sans, tebal 600, 700, dan 800 (fallback: Nunito) | Label, tombol, navigasi, kicker seksi, angka KPI, total, dan harga |
| `font-body` | Inter, tebal 400, 500, dan 600 | Paragraf, deskripsi, formulir, dan isi tabel |

Ketiga famili font tetap dimuat dari Google Fonts di `templates/base.html` dengan Plus Jakarta Sans (bobot 500–800) sebagai tulang punggung judul, UI, serta angka penting, Inter (bobot 400–600) untuk teks isi, dan Nunito hanya sebagai fallback di stack font.

Skala tipografi utama:
- Judul hero: `font-judul text-5xl lg:text-6xl font-extrabold tracking-tight`
- Judul halaman: `font-judul text-3xl sm:text-4xl font-extrabold tracking-tight`
- Kicker seksi: `.section-kicker` (`font-ui text-xs font-bold uppercase tracking-widest`)
- Teks isi: `font-body text-base leading-relaxed`
- Angka penting (harga, KPI, total): `font-ui font-extrabold` dengan angka tabular (`font-feature-settings: "tnum" 1`) supaya kolom angka dan harga rata dengan rapi.

## Ikon Lucide

Ikon memakai **Lucide** (gratis, lisensi ISC) yang dimuat lewat CDN UMD terpin `https://unpkg.com/lucide@1.94.0/dist/umd/lucide.min.js` di `templates/base.html`, menggunakan atribut `<i data-lucide="nama-ikon"></i>` lalu dirender oleh `lucide.createIcons()`.

Daftar ikon terverifikasi (`lucide@1.94.0`):

| Dipakai untuk | Nama ikon (`data-lucide`) |
| --- | --- |
| Navigasi Katalog Kamar, empty state katalog | `home` |
| Navigasi Tagihan, KPI Tagihan Belum Lunas, empty state tagihan | `receipt` |
| Navigasi Tiket Aduan, KPI Tiket Open, empty state tiket | `ticket` |
| Gambar pengganti foto kamar, KPI Kamar Terisi | `bed-double` |
| Tombol Ajukan Survei | `calendar-check` |
| KPI Pemasukan Lunas | `wallet` |
| Navigasi Dashboard | `chart-column` |
| Navigasi Dokumentasi API | `book` |
| Tombol Bayar Sekarang | `banknote` |
| Tombol Keluar | `log-out` |
| Tautan dan tombol Masuk | `log-in` |
| Tombol Lihat Detail, Lihat Tagihan | `eye` |
| Tautan Kembali ke Katalog | `arrow-left` |
| Tombol Unduh CSV, Unduh PDF | `download` |
| Tombol Simulasikan Berhasil, Terima verifikasi | `check` |
| Tombol Simulasikan Gagal, Tolak verifikasi | `x` |
| Tombol Unggah bukti transfer | `upload` |
| Tombol Buat Tiket | `plus` |
| Tombol Filter katalog | `search` |
| Notifikasi tagihan, pembayaran, dan tiket | `bell` |
| Informasi batas waktu SLA tiket | `clock` |
| Tindak lanjut penanganan tiket | `wrench` |
| Penanda tiket melewati batas SLA | `triangle-alert` |
| Navigasi Rekap Bulanan | `file-text` |
| Tombol menu navigasi ponsel | `menu` |
| Grafik okupansi kamar | `chart-pie` |
| Pilihan periode rekap bulanan | `calendar` |

## Komponen

### Kartu kamar

Foto di atas, lalu nomor kamar, tipe, harga Rp550.000 per bulan, fasilitas, dan tombol Lihat Detail warna amber. Badge Kosong hijau dan badge Terisi merah di sudut kanan atas kartu.

### Badge status

Badge berbentuk pil kecil dengan teks tebal ukuran kecil. Latar badge memakai warna status yang sangat muda, contoh hijau muda untuk Lunas dan merah muda untuk Terlambat.

### Tombol

- Tombol utama teal untuk Masuk dan Unduh PDF
- Tombol amber untuk Booking Survei dan Bayar Sekarang
- Tombol putih berbingkai untuk aksi sekunder seperti Unduh CSV dan Simulasikan Gagal

### Tabel

Judul kolom memakai Plus Jakarta Sans tebal ukuran kecil warna teks sekunder. Baris dipisah garis tipis. Status memakai badge, bukan teks polos.

### Dashboard pemilik

Empat kartu KPI di baris atas (pemasukan bulan berjalan, tagihan belum lunas, kamar terisi, dan tiket open), dua grafik berdampingan di bawahnya (grafik garis pemasukan per bulan warna teal primer dan grafik donat okupansi kamar warna teal primer serta amber), lalu daftar tagihan terbaru, tiket terbaru, pembayaran terbaru, dan notifikasi terbaru. Di layar ponsel (lebar 390px), sidebar berubah menjadi bar atas responsif dengan menu lipat dan baris tabel berubah menjadi kartu ringkas agar bebas scroll horizontal.
