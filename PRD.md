# PRD Sistem Informasi Pengelolaan Rumah Kos

## 1. Latar belakang

Kost Bapak Sugiono di Kota Semarang mempunyai sepuluh kamar dengan tarif Rp550.000 per bulan. Pengelolaan masih manual, mulai dari pencatatan pembayaran, pengingat jatuh tempo, sampai aduan fasilitas yang tersebar. Dokumen ini mengunci kebutuhan produk yang dibangun, supaya agen AI yang menulis kode tidak menebak dan tidak menambah fitur di luar kesepakatan.

## 2. Tujuan

- Calon penghuni bisa melihat katalog kamar dan mengajukan survei tanpa datang dulu
- Penghuni bisa melihat tagihan, membayar, dan mengadu fasilitas dari satu tempat
- Pemilik dan penjaga bisa memverifikasi pembayaran, menangani tiket, dan melihat rekap pemasukan

## 3. Ruang lingkup

### 3.1 Yang dibuat

- Katalog kamar dan booking survei
- Tagihan otomatis dan pengingat jatuh tempo
- Pembayaran manual dengan bukti transfer
- Simulator gateway lokal pengganti Midtrans
- Tiket aduan fasilitas dengan SLA
- Rekap dan ekspor PDF atau CSV
- Autentikasi JWT untuk API dan session auth untuk halaman web
- Kelola data induk kamar, penghuni, dan parameter sistem

### 3.2 Yang tidak dibuat

- Integrasi Midtrans atau gateway pembayaran sungguhan
- Integrasi WhatsApp Business API otomatis (notifikasi tetap di dalam aplikasi; pengecualian yang disetujui: tautan pesan WhatsApp `wa.me` untuk pemesanan kamar di beranda bila nomor dikonfigurasi)
- Aplikasi mobile terpisah, tampilan mobile diwujudkan dengan desain responsif
- Fitur untuk kos kedua, proyek ini hanya untuk Kost Bapak Sugiono

## 4. Pengguna dan peran

| Peran | Hak utama |
| --- | --- |
| Calon penghuni | Melihat katalog dan mengajukan survei setelah masuk |
| Penghuni | Melihat tagihan sendiri, membayar, dan membuat tiket |
| Penjaga | Mengelola kamar, mengonfirmasi booking, memverifikasi bayar, menangani tiket |
| Pemilik | Semua hak penjaga ditambah rekap dan ubah parameter sistem |

## 5. Kebutuhan fungsional

- FR-01. Sistem menampilkan katalog sepuluh kamar beserta nomor, tipe, harga, status, dan fasilitas
- FR-02. Sistem menampilkan detail satu kamar beserta foto dan tombol Ajukan Survei
- FR-03. Pengguna yang sudah masuk bisa mengajukan booking survei untuk kamar kosong
- FR-04. Pemilik atau penjaga mengonfirmasi atau menolak booking, konfirmasi paling lambat 24 jam
- FR-05. Sistem membuat tagihan bulanan Rp550.000 untuk setiap hunian aktif
- FR-06. Sistem membuat pengingat tagihan H-3, H-1, H, dan H+1
- FR-07. Penghuni membayar manual lewat Transfer Bank atau QRIS statis dengan mengunggah bukti
- FR-08. Pemilik atau penjaga menerima atau menolak bukti bayar manual
- FR-09. Penghuni membayar lewat simulator gateway dan status berubah lewat webhook terverifikasi
- FR-10. Penghuni aktif membuat tiket aduan dengan prioritas Tinggi, Sedang, atau Rendah
- FR-11. Pemilik atau penjaga mengubah status tiket dan menulis tindak lanjut
- FR-12. Pemilik melihat dashboard berisi KPI, grafik pemasukan, pembayaran terbaru, dan tiket terbaru
- FR-13. Pemilik mengunduh rekap sebagai PDF atau CSV
- FR-14. Sistem menyimpan notifikasi tagihan, pembayaran, dan tiket di dalam aplikasi

## 6. Aturan bisnis

- BR-01. Tagihan dibuat H-7 sebelum jatuh tempo. Pengingat dikirim H-3, H-1, H, dan H+1. SLA tiket Tinggi 2 jam respons dan 24 jam selesai, Sedang 8 jam respons dan 72 jam selesai, Rendah 24 jam respons dan 168 jam selesai
- BR-02. Pembayaran digital valid hanya setelah verifikasi gateway dan jumlah serta order cocok. Pembayaran luar sistem dicatat beserta alasannya
- BR-03. Satu kamar hanya boleh punya satu penghuni aktif. Hanya penghuni aktif yang boleh membayar dan membuat tiket
- BR-04. Konfirmasi booking paling lambat 24 jam sejak booking dibuat
- BR-05. Log insiden hanya boleh ditambah, tidak boleh dihapus
- BR-06. Penghuni baru wajib bayar tiga bulan di muka dan tidak boleh pindah atau mengakhiri hunian dalam tiga bulan pertama

## 7. Model data

Empat belas tabel dari ERD dokumen rancangan dipakai apa adanya.

- pengguna, berisi akun dan peran
- kamar, berisi nomor, tipe, harga, status, fasilitas, dan foto
- hunian, berisi masa tinggal penghuni di satu kamar
- booking_survei, berisi permintaan survei kamar
- tagihan, berisi periode, jumlah, jatuh tempo, dan status
- transaksi_pembayaran, berisi order id, metode, bukti, dan status
- notifikasi, berisi pesan untuk penghuni dan pengelola
- jadwal_pengingat, berisi jadwal H-3, H-1, H, dan H+1
- parameter_sistem, berisi tarif dan rekening pembayaran
- tiket_komplain, berisi aduan beserta prioritas dan SLA
- tindak_lanjut_tiket, berisi catatan penanganan tiket
- sla_tiket, berisi batas respons dan selesai per prioritas
- log_insiden_kehilangan, catatan_log_insiden, dan detail_barang_hilang untuk insiden kehilangan

## 8. Alur pembayaran

### 8.1 Pembayaran manual

1. Penghuni membuka tagihan dan memilih Transfer Bank atau QRIS statis
2. Sistem menampilkan rekening atau QRIS milik pemilik beserta jumlah Rp550.000
3. Penghuni membayar lewat bank atau e-wallet lalu mengunggah foto bukti
4. Status tagihan menjadi Menunggu Verifikasi
5. Pemilik atau penjaga menekan Terima sehingga tagihan menjadi Lunas, atau menekan Tolak sehingga tagihan kembali Menunggu

### 8.2 Simulator gateway

1. Penghuni menekan Bayar Sekarang pada tagihan
2. Sistem membuat transaksi simulator dengan order id unik lalu membuka halaman simulasi
3. Penghuni memilih Berhasil atau Gagal di halaman simulasi
4. Simulator mengirim notifikasi bertanda tangan HMAC-SHA512 ke webhook
5. Webhook memeriksa tanda tangan, order id, dan jumlah, lalu mengubah status menjadi Lunas bila semua cocok
6. Notifikasi yang sama dikirim dua kali hanya diproses satu kali

### 8.3 Perubahan status

- Menunggu menjadi Menunggu Verifikasi saat bukti diunggah atau simulator dimulai
- Menunggu Verifikasi menjadi Lunas saat bukti diterima atau webhook terverifikasi
- Menunggu Verifikasi menjadi Menunggu saat bukti ditolak
- Menunggu menjadi Terlambat saat melewati jatuh tempo tanpa bayar
- Status Lunas tidak boleh diubah manual

## 9. Kriteria penerimaan

- FR-01 dan FR-02. Katalog menampilkan sepuluh kamar setelah seed, harga setiap kamar Rp550.000
- FR-03 dan FR-04. Booking tanpa token ditolak 401, booking berhasil 201, konfirmasi lewat 24 jam ditolak 409
- FR-05 dan FR-06. Perintah buat_tagihan membuat tagihan periode berikut satu kali per hunian, pengingat dibuat empat jadwal per tagihan
- FR-07 dan FR-08. Bayar manual berhasil 201, tagihan menjadi Menunggu Verifikasi, verifikasi terima membuat tagihan Lunas, verifikasi tolak membuat tagihan kembali Menunggu
- FR-09. Webhook dengan tanda tangan benar membuat tagihan Lunas, tanda tangan salah ditolak 403, notifikasi ganda hanya diproses satu kali
- FR-10 dan FR-11. Penghuni aktif membuat tiket 201 dengan SLA sesuai prioritas, pengguna tanpa hunian aktif ditolak 403, penjaga mengubah status 200
- FR-12 dan FR-13. Dashboard pemilik menampilkan KPI dan grafik, rekap PDF dan CSV bisa diunduh
- FR-14. Pengingat yang waktunya tiba tercatat sebagai notifikasi

## 10. Keputusan terkunci

- Stack Django 5.2, Django Ninja, PostgreSQL, Redis, Celery, dan Tailwind CSS
- Tanpa Midtrans, pembayaran memakai manual dan simulator gateway lokal
- Notifikasi otomatis hanya di dalam aplikasi (tanpa WhatsApp Business API). Pengecualian disetujui: tautan pesan WhatsApp `wa.me` untuk pemesanan kamar di beranda bila nomor dikonfigurasi di `ParameterSistem` (`NOMOR_WHATSAPP`) atau `.env` (`WHATSAPP_NUMBER`), berdampingan dengan alur booking survei di dalam aplikasi
- Tema teal dan amber, font Nunito untuk judul besar, Plus Jakarta Sans untuk judul antarmuka, Inter untuk isi
- Ikon Lucide (gratis, lisensi ISC), dimuat lewat CDN UMD terpin dengan atribut data-lucide dan lucide.createIcons()
- Satu kos, Kost Bapak Sugiono, sepuluh kamar, tarif Rp550.000 per bulan

## 11. Batasan dan asumsi

- Uang yang bergerak di simulator bukan uang asli, hanya untuk demo
- Rekening dan QRIS di parameter sistem adalah contoh dan harus diganti nomor asli pemilik
- Foto kamar dan bukti bayar disimpan di media lokal pada tahap ini
- Akun demo di seed hanya untuk pengembangan dan demo, bukan untuk produksi
