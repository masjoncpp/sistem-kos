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
| Tombol dan info pesan WhatsApp beranda | `message-circle` |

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

## Beranda Tabletop (`landing.html` & `landing.css`)

Beranda publik (`/`, saat tidak ada filter aktif) memakai arah desain **tabletop** di `templates/landing.html`, `static/css/landing.css`, dan `static/js/landing.js` dengan tetap menjaga palet teal/amber, tipografi Plus Jakarta Sans / Inter, dan ikon Lucide. Halaman terdiri dari delapan seksi berurutan:

1. **Opening (`.lp-opening-shell` & `.ts-tabletop`):** permukaan opening full-bleed bernuansa teal lembut dengan papan meja gelap (`.lp-table-surface`) berisi tiga lembar kartu ringkasan (Ringkasan, Tarif, Contoh Kamar) yang dapat dipilih lewat tombol atau digeser di layar lebar.
2. **Ketersediaan 10 kamar (`.piece-2`):** band full-bleed berisi 10 ubin nomor kamar yang tersinkron dengan panel pratinjau.
3. **Dua cara pesan survei (`.piece-3`):** transisi tumpukan kartu saat scroll.
4. **Katalog kamar & panel pilihan aktif (`.piece-4`):** daftar seluruh kamar dari database yang menyinkronkan panel detail kamar terpilih.
5. **Aturan hunian (`.piece-5`):** ringkasan ketentuan satu penghuni per kamar dan bayar awal 3 bulan.
6. **Biaya & jadwal (`.piece-6`):** perbandingan 4 kolom (tarif, tagihan H-7 & pengingat, metode bayar, dan SLA aduan).
7. **Alur & fasilitas (`.piece-7`):** empat langkah menempati kamar dan daftar fasilitas dari database.
8. **Pembuat draf pesan WhatsApp (`.piece-8`):** tautan `wa.me` hanya muncul bila nomor dikonfigurasi lewat `ParameterSistem` (`NOMOR_WHATSAPP`) atau `.env` (`WHATSAPP_NUMBER`); bila belum diatur, tampil status *"Nomor WhatsApp belum diatur."* beserta tombol salin draf dan jalur survei dalam aplikasi.

### Token CSS khusus beranda (`static/css/landing.css`)

| Token CSS | Nilai | Pemakaian |
| --- | --- | --- |
| `--lp-teal` / `--lp-teal-dark` / `--lp-teal-deep` | `#0d9488` / `#0f766e` / `#0b5650` | Papan meja tabletop, kartu alur, tautan, dan footer beranda |
| `--lp-teal-soft` / `--lp-teal-tint` | `#eaf5f3` / `#d7eeea` | Latar band ketersediaan kamar, kotak draf pesan, garis tepi |
| `--lp-amber` / `--lp-amber-hover` / `--lp-amber-soft` | `#f59e0b` / `#d97706` / `#fffbeb` | Tombol aksi utama (`.lp-btn-primary`), lembar tarif, catatan konfigurasi |
| `--lp-bg` / `--lp-surface` | `#f8fafc` / `#ffffff` | Latar halaman dan permukaan kartu/panel |
| `--lp-ink` / `--lp-muted` | `#0f172a` / `#475569` | Teks utama dan teks pendukung |
| `--lp-vacant*` / `--lp-full*` | `#15803d` / `#b91c1c` | Pill dan titik status Kosong dan Terisi |
| `--lp-font-display` / `--lp-font-body` | Plus Jakarta Sans (fallback Nunito) / Inter | Judul/UI/angka dan teks isi beranda |
| `--lp-max` | `90rem` | Lebar maksimum konten di dalam band full-bleed |

### Tekstur permukaan opening (`static/img/`)

Tekstur opening bersifat statis (tanpa animasi, tidak mengganggu `prefers-reduced-motion`) dan disajikan langsung dari folder `static/img/` sebagai SVG ringan:

| Nama tekstur | File sumber | Pemakaian |
| --- | --- | --- |
| Tekstur kertas halus (*paper grain*) | `static/img/tekstur-kertas.svg` | Latar mint pucat `.lp-opening-shell::before` dipadukan vignette radial lembut agar area kerja terasa bertekstur tanpa mengurangi kontras teks |
| Tekstur serat meja (*woven fiber*) | `static/img/tekstur-meja.svg` | Permukaan meja teal `.lp-table-surface::before` dipadukan highlight tepi atas dan bayangan halus tepi bawah agar terasa nyata di belakang lembar kartu putih |

## Komponen TasteSkill (`ts-menu` dan `ts-transition`)

- **`ts-menu` (`static/css/ts-menu.css`, `static/js/ts-menu.js`):** dipasang pada `<nav class="menu" data-ts-menu="Menu">` di `templates/landing.html`. Di layar lebar tautan tampil datar; pada lebar `<= 760px` bila tautan padat/melipat, tautan diringkas ke tombol lipat `button.ts-fold` (dengan status `aria-expanded`) dan panel `popover="auto"` (`.ts-routes`). Tautan bertanda `data-ts-keep` (seperti *Masuk* / *Dashboard*) tetap diprioritaskan tampil bila ruang cukup.
- **`ts-transition` (`static/css/ts-transition.css`, `static/js/ts-transition.js`):** menggerakkan adegan tumpukan kartu `[data-taste-shift="stack"]` pada seksi 3 beranda saat pengguna menggulir halaman, dan otomatis berhenti pada `prefers-reduced-motion: reduce`.

## Animasi Antarmuka (`input.css` dan `animasi.js`)

Mesin animasi dimuat sekali lewat `<script src="{% static 'js/animasi.js' %}" defer></script>` di `templates/base.html`, sedangkan keyframes dan class utilitasnya didefinisikan di `static/css/input.css` lalu dikompilasi ke `static/css/output.css`.

Prinsip keamanan:
- `animasi.js` menambahkan class `js` pada `<html>` saat berjalan. Keadaan tersembunyi `.js .reveal` dan `.js .bar-fill` hanya aktif bila `html.js` ada, sehingga bila JavaScript dimatikan seluruh konten tetap terlihat normal.
- Semua animasi hanya memakai `transform` dan `opacity` serta otomatis dimatikan pada `@media (prefers-reduced-motion: reduce)`.

| Class / Atribut | Cara memakai | Efek |
| --- | --- | --- |
| `.reveal` | Tambahkan pada kartu kamar, kartu KPI/grafik, seksi tabel, atau panel empty state | Masuk halus dari bawah saat memasuki viewport (`.reveal-visible`) dengan stagger otomatis |
| `data-count-up`, `data-count-up-value`, `data-count-up-format` (`angka`/`rupiah`) | Tambahkan pada angka KPI (`dashboard_pemilik.html`, `rekap_bulanan.html`); untuk pecahan seperti `1 / 10`, bungkus pembilang dengan `<span data-count-up-angka>` | Menghitung naik selama 800ms lalu mengembalikan `innerHTML` asli dari server agar nilai akhir persis tanpa selisih pembulatan |
| `.bar-fill` + `data-bar-fill="1"` | Tambahkan pada bilah progres yang sudah memiliki lebar persentase dari server (contoh okupansi di `rekap_bulanan.html`) | Mengisi bilah dari kiri memakai `scaleX` (`.bar-fill-aktif`) saat terlihat |
| `data-toast` + `data-toast-tutup` + `.slide-in` | Dipakai pada pesan Django di `templates/base.html` | Masuk dari kanan, dapat ditutup tombol `x`, dan hilang otomatis setelah 6 detik |
| `data-animasi-modal` | Tambahkan pada panel formulir yang dibuka/tutup dengan class `hidden` (booking survei, bayar manual, buat tiket, filter mobile) | Transisi buka `.modal-in` dan tutup `.modal-out` |
| `.tombol-shimmer` | Tambahkan pada tombol aksi utama warna amber | Kilau ringan melintas saat hover/fokus |
| `.pulse-dot` / `.pulse-badge` | Tambahkan pada titik status kamar kosong atau badge peringatan Terlambat/Lewat SLA | Denyut lembut yang tetap tenang |
| `.baris-tabel` / `.sla-sisa-teks` | Tambahkan pada `<tr>` tabel dan penanda sisa waktu SLA | Transisi hover baris dan perubahan teks SLA yang halus |
