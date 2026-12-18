# LAPORAN PROYEK AKHIR PEMROGRAMAN

## SISTEM PEMESANAN TIKET BIOSKOP "CINEMA XXI"

**Mata Kuliah:** Dasar Pemrograman
**Bahasa Pemrograman:** Python
**Antarmuka:** Tkinter (GUI desktop)
**Basis Data:** SQLite
**Anggota Kelompok:** Aul, Fadil, Ilham, Raka, Shohib

---

## DAFTAR ISI

1. BAB I PENDAHULUAN
2. BAB II LANDASAN TEORI
3. BAB III PERANCANGAN SISTEM
4. BAB IV IMPLEMENTASI DAN PENGUJIAN
5. BAB V PENUTUP
6. LAMPIRAN A - PENJELASAN KODE PER MODUL
7. LAMPIRAN B - ANTISIPASI PERTANYAAN DOSEN
8. LAMPIRAN C - KAMUS ISTILAH

---

# BAB I PENDAHULUAN

### 1.1 Latar Belakang

Pemesanan tiket bioskop secara manual di loket memiliki beberapa kelemahan:
pengunjung harus antre, sulit melihat sisa kursi secara langsung, dan
pencatatan transaksi rawan salah tulis. Aplikasi desktop **"CINEMA XXI"**
dibuat untuk membantu proses pemesanan tiket mulai dari melihat daftar film,
memilih jadwal, memilih kursi, menghitung diskon dan pajak, membayar,
mencetak struk, sampai menyimpan riwayat transaksi secara permanen.

Aplikasi dikembangkan oleh lima orang dengan pembagian modul yang jelas.
Setiap file kode diberi komentar berbahasa Indonesia agar logika mudah
dijelaskan saat evaluasi individu.

### 1.2 Rumusan Masalah

1. Bagaimana merancang aplikasi pemesanan tiket bioskop desktop yang terstruktur?
2. Bagaimana mencegah dua pelanggan memesan kursi yang sama?
3. Bagaimana menghitung diskon promo dan PPN 10% serta menyimpan transaksi secara aman?
4. Bagaimana membedakan hak akses admin dan pelanggan?

### 1.3 Tujuan

1. Membuat aplikasi pemesanan tiket bioskop dengan Python, Tkinter, dan SQLite.
2. Menerapkan operasi CRUD pada film, studio, jadwal, dan promo.
3. Menerapkan transaksi database atomik, validasi input, autentikasi, dan laporan agregasi.
4. Melatih kerja kelompok dengan modularisasi dan pembagian tanggung jawab per modul.

### 1.4 Manfaat

- **Bagi pengguna:** memilih film, jadwal, dan kursi dengan cepat serta mendapat struk.
- **Bagi admin:** mengelola master data, promo, dan melihat laporan penjualan.
- **Bagi penulis:** memahami alur aplikasi nyata mulai dari basis data sampai antarmuka.

### 1.5 Batasan Masalah

1. Aplikasi berjalan lokal di desktop, bukan aplikasi web atau mobile.
2. Pembayaran disimulasikan; tidak terhubung ke payment gateway sungguhan.
3. Ukuran studio dapat diatur (baris 1-26, kolom 1-20) dan kursi dibuat otomatis per jadwal.
4. Refund pembatalan bersifat simulasi sebesar total pembayaran yang tercatat.
5. Poster film dibuat dengan script Pillow terpisah; aplikasi hanya membaca PNG.

---

# BAB II LANDASAN TEORI

### 2.1 Python

Python adalah bahasa pemrograman tingkat tinggi yang mudah dibaca. Proyek ini
memakai Python 3.12 dengan modul bawaan seperti `sqlite3`, `tkinter`, `hashlib`,
`hmac`, `secrets`, `datetime`, `unittest`, `re`, dan `os`.

### 2.2 Tkinter

Tkinter adalah library GUI bawaan Python untuk membuat jendela, tombol, input,
tabel, dan area scroll. Pada proyek ini Tkinter dipakai untuk seluruh halaman
aplikasi dengan tema gelap (dark mode).

### 2.3 SQLite

SQLite adalah database ringan berbasis file `.db` tanpa server terpisah. Proyek
ini memakai SQLite melalui modul `sqlite3` dengan pengaturan `row_factory` agar
hasil query dapat diakses lewat nama kolom, serta `PRAGMA foreign_keys = ON`
agar relasi antar tabel benar-benar dijaga.

### 2.4 Hashing Password

Password tidak disimpan apa adanya. Password diubah menjadi hash memakai
**PBKDF2-HMAC-SHA256** dengan **salt** acak. Saat login, password dicek ulang
memakai `hmac.compare_digest` agar aman dari serangan timing.

### 2.5 Transaksi Atomik

Transaksi atomik berarti semua perintah database berhasil bersama atau batal
bersama. Pemesanan tiket memakai `BEGIN IMMEDIATE`, lalu `COMMIT` bila semua
langkah sukses. Jika ada error, dilakukan `ROLLBACK` sehingga kursi tidak
terkunci, kuota promo tidak berkurang, dan tidak ada data setengah jadi.

### 2.6 Modularisasi

Kode dipecah menjadi beberapa file sesuai tanggung jawab: tampilan (`view_*.py`),
logika bisnis (`film.py`, `jadwal.py`, `tiket.py`, `promo.py`, `riwayat.py`,
`laporan.py`, `auth.py`), fondasi (`database.py`, `errors.py`), komponen UI
bersama (`ui.py`), dan pengatur aplikasi (`app.py`).

### 2.7 Pengujian Perangkat Lunak

Pengujian otomatis memakai modul `unittest`. Test backend memakai database
sementara melalui environment variable `BIOSKOP_DB` agar database asli tidak
terganggu. Test GUI (smoke test) memastikan setiap halaman dapat dirender tanpa
error.

---

# BAB III PERANCANGAN SISTEM

### 3.1 Deskripsi Fitur dan Halaman

1. **Login & Registrasi** - pelanggan masuk atau mendaftar akun baru.
2. **Dashboard Film** - kartu film dengan poster, pencarian judul, filter genre.
3. **Pilih Jadwal** - daftar jadwal tayang per film dan sisa kursi.
4. **Pilih Kursi** - peta kursi studio; warna hijau tersedia, biru dipilih, merah gelap sudah dipesan.
5. **Checkout** - rincian pesanan, kode promo, subtotal, diskon, PPN 10%, total, metode bayar, uang & kembalian.
6. **Struk** - bukti pembayaran berisi kode booking unik dan tombol simpan `.txt`.
7. **Riwayat** - pelanggan melihat transaksi sendiri; admin melihat semua; cari kode booking; batalkan pesanan.
8. **Menu Admin** - kelola film, studio, jadwal, promo, dan laporan.
9. **Laporan** - ringkasan pendapatan, pendapatan harian, okupansi jadwal, film terpopuler.

### 3.2 Arsitektur Berlapis

```
+-------------------------------------------------------------+
|  Tampilan (view_auth, view_film, view_booking,             |
|             view_riwayat, view_admin, ui)                   |
|  - Membuat widget, menampilkan pesan, meneruskan aksi       |
+-----------------------------+-------------------------------+
                              | memanggil fungsi service
+-----------------------------v-------------------------------+
|  Logika Bisnis (auth, film, jadwal, promo, tiket,          |
|                 riwayat, laporan)                           |
|  - Validasi aturan, transaksi atomik, query SQL            |
+-----------------------------+-------------------------------+
                              | get_connection()
+-----------------------------v-------------------------------+
|  Fondasi (database, errors)                                 |
|  - Koneksi SQLite, skema tabel, seed, kelas error           |
+-------------------------------------------------------------+
```

`app.py` berperan sebagai *shell* dan *router*: menyimpan sesi pengguna,
mengatur perpindahan halaman, serta menjaga halaman admin. `view_*.py` tidak
saling mengimpor agar tidak terjadi ketergantungan melingkar.

### 3.3 Struktur Basis Data

Database `data/bioskop.db` terdiri dari **8 tabel**:

| Tabel | Fungsi | Kolom Penting |
|---|---|---|
| `users` | Akun pengguna | id, nama, username (UNIQUE), password_hash, salt, role (admin/pelanggan) |
| `film` | Data film | id, judul, genre, durasi, rating, sinopsis |
| `studio` | Data studio | id, nama (UNIQUE), baris, kolom |
| `jadwal` | Jadwal tayang | id, film_id, studio_id, tanggal, jam, harga; UNIQUE studio+tanggal+jam |
| `kursi` | Kursi per jadwal | id, jadwal_id, nomor_kursi, status (tersedia/dipesan); ON DELETE CASCADE |
| `promo` | Kode promo | id, kode (UNIQUE), tipe, nilai, minimal_belanja, kuota, terpakai, aktif, kadaluarsa |
| `pemesanan` | Transaksi | id, kode_booking (UNIQUE), user_id, jadwal_id, tanggal_pesan, jumlah_tiket, subtotal, kode_promo, diskon, pajak, total_bayar, uang_bayar, kembalian, metode_bayar, status, waktu_batal |
| `detail_pemesanan` | Kursi per transaksi | id, pemesanan_id, nomor_kursi, harga_satuan; ON DELETE CASCADE |

**Relasi antar tabel:**

- `users` 1 : banyak `pemesanan` melalui `pemesanan.user_id`.
- `film` 1 : banyak `jadwal` melalui `jadwal.film_id`.
- `studio` 1 : banyak `jadwal` melalui `jadwal.studio_id`.
- `jadwal` 1 : banyak `kursi` melalui `kursi.jadwal_id` (cascade hapus).
- `jadwal` 1 : banyak `pemesanan` melalui `pemesanan.jadwal_id`.
- `pemesanan` 1 : banyak `detail_pemesanan` melalui `detail_pemesanan.pemesanan_id` (cascade hapus).
- `promo` dipakai oleh `pemesanan` melalui kolom teks `kode_promo` (riwayat tetap ada walau promo dihapus).

### 3.4 Aturan Bisnis Utama

1. **Akun:** admin dapat mengelola master data, promo, dan laporan; pelanggan hanya memesan dan melihat riwayatnya sendiri.
2. **Kursi:** dibuat otomatis saat jadwal ditambahkan sesuai ukuran studio; satu kursi hanya untuk satu jadwal.
3. **Harga:** disimpan di jadwal, bukan di film, sehingga satu film bisa memiliki harga berbeda di jadwal berbeda.
4. **Perhitungan biaya:** subtotal = harga x jumlah tiket; diskon promo (persen dibulatkan ke bawah, nominal tidak melebihi subtotal); PPN 10% dihitung dari (subtotal - diskon); total = subtotal - diskon + PPN.
5. **Pembayaran Tunai:** uang diterima wajib angka dan minimal sebesar total; kembalian = uang - total. QRIS/Debit disimulasikan bayar pas.
6. **Kode booking:** format `XXI-YYYYMMDD-XXXXXX` (6 digit heksadesimal acak) dan dijamin unik.
7. **Proteksi hapus/ubah:** film yang masih punya jadwal tidak bisa dihapus; studio yang dipakai jadwal tidak bisa dihapus dan ukurannya tidak bisa diubah; jadwal yang sudah punya riwayat pemesanan tidak bisa diubah/dihapus.
8. **Pembatalan:** hanya pemilik atau admin; hanya status aktif; kursi kembali tersedia; kuota promo dikurangi (minimal 0); refund simulasi = total_bayar.

### 3.5 Alur Pemesanan

```
[Mulai] -> Login/Registrasi -> Dashboard (cari/filter film)
   -> Pilih Jadwal -> Pilih Kursi (klik kursi tersedia)
   -> Checkout (opsional promo) -> Hitung subtotal, diskon, PPN, total
   -> Pilih metode bayar -> Validasi uang (Tunai) / bayar pas (QRIS, Debit)
   -> buat_pemesanan() ATOMIK: BEGIN IMMEDIATE -> cek ulang kursi
      -> pakai kuota promo -> INSERT pemesanan + detail
      -> UPDATE kursi menjadi dipesan -> COMMIT
   -> Struk (simpan .txt) -> Riwayat / Dashboard
```

### 3.6 Pembagian Tugas Anggota

| Anggota | Tanggung Jawab Utama | File yang Dikerjakan |
|---|---|---|
| Aul | Fondasi database & seed, autentikasi, komponen UI bersama, shell/router aplikasi, halaman login/registrasi | `database.py`, `errors.py`, `auth.py`, `ui.py`, `app.py`, `view_auth.py`, `main.py` |
| Fadil | Master data film, studio, jadwal; dashboard & pilih jadwal; halaman admin film/studio/jadwal | `film.py`, `jadwal.py`, `view_film.py` |
| Ilham | Mesin pemesanan atomik, perhitungan biaya & promo, pilih kursi, checkout, struk | `tiket.py`, `view_booking.py` |
| Raka | Riwayat pemesanan, pencarian kode booking, pembatalan & refund simulasi | `riwayat.py`, `view_riwayat.py` |
| Shohib | Promo/diskon, laporan & statistik, halaman kelola promo & laporan | `promo.py`, `laporan.py`, `view_admin.py` |

Seluruh anggota juga menulis test untuk modulnya di folder `tests/` dan saling
memeriksa integrasi antar modul.

### 3.7 Rancangan Antarmuka

- Tema gelap: latar utama biru tua, kartu abu kebiruan, aksen biru/hijau/kuning/merah.
- Tombol dibuat dengan `tk.Label` yang diberi event klik dan hover, bukan `tk.Button`, karena `tk.Button` di macOS mengabaikan warna latar.
- Setiap halaman diawali `app.clear()` untuk menghapus widget lama, lalu dibangun ulang.
- Area daftar panjang (kartu film, peta kursi, checkout, tabel laporan) memakai `ui.area_scroll()` agar dapat digulir.
- Tabel data memakai `ttk.Treeview` dengan scrollbar vertikal.

---

# BAB IV IMPLEMENTASI DAN PENGUJIAN

### 4.1 Implementasi per Modul

**a. `database.py`** - menyediakan `get_connection()` (SQLite, `row_factory`, foreign key, busy timeout), `SKEMA_SQL` untuk 8 tabel, `init_db()` untuk membuat tabel dan mengisi data contoh, serta `_isi_data_contoh()` untuk seed: 2 user, 2 studio, 4 film, 7 jadwal + kursi, dan 2 promo.

**b. `errors.py`** - mendefinisikan `AppError` dan turunannya: `AuthError`, `FilmError`, `JadwalError`, `PromoError`, `BookingError`. Dengan pewarisan ini, tampilan cukup menangkap `AppError`.

**c. `auth.py`** - `register()` memvalidasi nama, username, password dan menyimpan hash + salt; `login()` memeriksa username dan mencocokkan password memakai `hmac.compare_digest`; objek user yang dikembalikan tidak memuat hash/salt.

**d. `film.py`** - CRUD film (`add_film`, `update_film`, `delete_film`), `get_all_films`, `get_film_by_id`, `cari_film` (pencarian judul dengan `LIKE` dan filter genre), `get_genres`. Penghapusan ditolak bila film masih punya jadwal.

**e. `jadwal.py`** - CRUD studio (`tambah_studio`, `update_studio`, `hapus_studio`) dan jadwal (`tambah_jadwal`, `update_jadwal`, `hapus_jadwal`). Saat jadwal dibuat, kursi otomatis dibuat sesuai `baris x kolom` studio dalam transaksi yang sama. Jadwal yang sudah memiliki pemesanan tidak dapat diubah atau dihapus.

**f. `promo.py`** - CRUD promo, validasi kode `^[A-Z0-9]{3,15}$`, tipe `persen`/`nominal`, minimal belanja, kuota, aktif, dan tanggal kadaluarsa. `hitung_diskon()` menghitung potongan; `pakai_promo()` menambah `terpakai` secara atomik dengan syarat kuota masih ada.

**g. `tiket.py`** - `get_kursi()` mengambil status kursi; `hitung_ringkasan()` menghitung subtotal, diskon, PPN 10%, total; `buat_pemesanan()` menjalankan transaksi atomik `BEGIN IMMEDIATE` sampai `COMMIT` dengan validasi ulang kursi, pembayaran, kuota promo, pembuatan kode booking, insert pemesanan/detail, dan update status kursi; `get_pemesanan_by_id()` mengambil data struk.

**h. `riwayat.py`** - `riwayat_user()`, `riwayat_semua()`, `cari_kode_booking()` (dengan batas kepemilikan untuk pelanggan), dan `batalkan_pemesanan()` yang mengubah status, mengembalikan kursi, serta mengembalikan kuota promo secara atomik.

**i. `laporan.py`** - `ringkasan_pendapatan()`, `pendapatan_harian()`, `okupansi_jadwal()`, dan `film_terpopuler()` memakai query agregasi `COUNT`, `SUM`, `GROUP BY`, `LEFT JOIN`, dan `CASE WHEN`. Hanya transaksi berstatus aktif yang dihitung.

**j. `ui.py`** - palet warna tema gelap, `gelapkan()`, `atur_gaya_tabel()`, `tombol()` berbasis Label, `kartu()`, `header()`, `entri()`, `combo()`, `area_scroll()`, dan `tabel()`.

**k. `app.py`** - kelas `BioskopApp`: membuat jendela, memuat poster dengan cache, menyimpan sesi `user`, guard `pastikan_login(admin=False)`, serta method router `show_login`, `show_dashboard`, `show_jadwal`, `show_kursi`, `show_checkout`, `show_struk`, `show_riwayat`, `show_kelola_*`, `show_laporan`, `logout`, `run`.

**l. `view_auth.py`, `view_film.py`, `view_booking.py`, `view_riwayat.py`, `view_admin.py`** - halaman-halaman GUI sesuai pembagian tugas. Semua memanggil service, menangkap `AppError`, dan menampilkan pesan yang ramah pengguna.

**m. `buat_poster.py` dan `buat_laporan_docx.py`** - script pendukung untuk membuat gambar poster dan mengubah laporan Markdown menjadi Word.

### 4.2 Cara Menjalankan

1. Pastikan Python 3.10 atau lebih baru yang memiliki Tk modern (disarankan Python 3.12).
2. Buka terminal pada folder proyek.
3. Jalankan: `python3.12 main.py`
4. Alternatif di macOS: klik dua kali `jalankan.command`.
5. Akun demo: admin `admin / admin123`; pelanggan `aul / aul123`, `shohib / shohib123`, `ilham / ilham123`, `fadil / fadil123`, dan `raka / raka123`.

> Catatan: Di macOS, hindari `python3` bawaan sistem karena memakai Tk lama
> yang dapat membuat tampilan kosong pada Mac Apple Silicon.

### 4.3 Pengujian Otomatis

Perintah pengujian:

```
python3.12 -m unittest discover -s tests -t . -v
```

Hasil: **60 test lulus (OK)** yang terdiri dari:

| File Test | Cakupan | Jumlah |
|---|---|---|
| `test_auth.py` | hash + salt, password salah, register/login, username duplikat, validasi | 8 |
| `test_film_jadwal.py` | CRUD film, pencarian/filter, CRUD studio, jadwal, kursi otomatis, proteksi hapus | 13 |
| `test_promo.py` | CRUD promo, diskon persen/nominal, minimal belanja, kuota, kadaluarsa | 9 |
| `test_tiket.py` | ringkasan biaya, tunai/non-tunai, atomik, double booking, promo, kode unik | 12 |
| `test_riwayat.py` | riwayat per user, cari kode, pembatalan, refund, kuota kembali | 6 |
| `test_laporan.py` | ringkasan aktif, filter tanggal, pendapatan harian, okupansi, film terpopuler | 6 |
| `test_gui_smoke.py` | render semua halaman, guard akses, format struk | 6 |

Total: 8 + 13 + 9 + 12 + 6 + 6 + 6 = **60 test**, semuanya lulus.

### 4.4 Pengujian Black Box

| No | Skenario | Input | Hasil yang Diharapkan | Status |
|---|---|---|---|---|
| 1 | Login admin | admin / admin123 | Masuk dashboard dengan menu admin | Berhasil |
| 2 | Login pelanggan | aul / aul123 (akun: aul, shohib, ilham, fadil, raka) | Masuk dashboard tanpa menu admin | Berhasil |
| 3 | Pelanggan buka halaman admin | Rute kelola promo | Ditolak dan kembali ke dashboard | Berhasil |
| 4 | Cari film & filter genre | Kata kunci dan genre | Kartu film sesuai filter tampil | Berhasil |
| 5 | Pilih kursi | Klik kursi hijau | Warna berubah biru dan total bertambah | Berhasil |
| 6 | Bayar tunai kurang | Uang < total | Peringatan uang kurang, data tidak tersimpan | Berhasil |
| 7 | Bayar tunai cukup | Uang >= total | Struk muncul, kursi terkunci, kembalian benar | Berhasil |
| 8 | Promo persen | HEMAT10, minimal belanja terpenuhi | Diskon 10% dihitung sebelum PPN | Berhasil |
| 9 | Promo tidak memenuhi syarat | Belanja di bawah minimal | Pesan gagal, total tetap, kuota tidak berkurang | Berhasil |
| 10 | Double booking | Dua pesanan kursi yang sama | Pesanan kedua ditolak dan di-rollback | Berhasil |
| 11 | Batalkan pesanan | Pilih transaksi aktif lalu batalkan | Status dibatalkan, kursi kembali tersedia, refund simulasi | Berhasil |
| 12 | CRUD film, studio, jadwal, promo | Tambah, ubah, hapus lewat form admin | Data berubah dan validasi/proteksi bekerja | Berhasil |
| 13 | Laporan | Buka laporan dan filter tanggal | Ringkasan serta 3 tabel statistik terisi | Berhasil |
| 14 | Simpan struk | Klik Simpan Struk (.txt) | File teks struk tersimpan | Berhasil |

### 4.5 Dokumentasi Tampilan

> (Tempelkan screenshot tiap halaman di sini: Login, Dashboard, Pilih Kursi,
> Checkout, Struk, Riwayat, Kelola Film, Kelola Promo, Laporan. Ambil screenshot
> sendiri agar laporan unik dan bebas plagiarisme.)

---

# BAB V PENUTUP

### 5.1 Kesimpulan

1. Aplikasi pemesanan tiket bioskop berhasil dibuat menggunakan Python, Tkinter, dan SQLite dengan pemisahan tampilan, logika bisnis, dan fondasi database.
2. Data film, studio, jadwal, kursi, promo, dan transaksi tersimpan permanen serta saling terhubung dengan foreign key.
3. Pemesanan dan pembatalan berjalan atomik sehingga mencegah kursi ganda dan menjaga konsistensi kuota promo.
4. Hak akses admin dan pelanggan berjalan sesuai aturan, dan laporan statistik dapat dihasilkan dari query agregasi.
5. Seluruh 60 test otomatis lulus, mencakup backend dan smoke test GUI.

### 5.2 Saran

1. Menambahkan integrasi payment gateway sungguhan untuk QRIS/Debit.
2. Menambahkan cetak struk ke PDF atau printer termal.
3. Menambahkan fitur jadwal berulang dan pengaturan tata letak kursi khusus (kelas VIP).
4. Mengembangkan aplikasi menjadi berbasis web atau mobile dengan API terpisah.

---

# LAMPIRAN A - PENJELASAN KODE PER MODUL

### A.1 Konsep Dasar yang Dipakai

| Konsep | Contoh dalam proyek |
|---|---|
| Variabel | `harga`, `total`, `terpilih` |
| Fungsi (`def`) | `hitung_ringkasan()`, `buat_pemesanan()`, `tampilkan_dashboard()` |
| Percabangan (`if/elif/else`) | cek uang cukup, cek role admin, cek status kursi |
| Perulangan (`for`) | membuat kursi A1.., mengisi baris tabel, menghapus widget |
| List & tuple | `daftar_kursi`, `METODE_BAYAR`, kolom tabel |
| Dictionary | `ringkasan`, data user, peta id dan label |
| Set | `terpilih` agar kursi tidak terpilih dua kali |
| Class & object | `BioskopApp` sebagai pengatur jendela dan router |
| Exception | `AppError`, `BookingError`, `PromoError` |
| SQL parameter `?` | `SELECT ... WHERE id = ?` mencegah SQL injection |
| Lambda | callback tombol: `lambda: app.show_jadwal(fid)` |
| Binding event | `<Button-1>` klik tombol, `<Return>` enter, `<KeyRelease>` input berubah |
| Transaksi | `BEGIN IMMEDIATE`, `commit()`, `rollback()` |

### A.2 Penjelasan Kode Tiap Anggota

**Aul - fondasi, auth, UI bersama, router**

- `database.py`: `get_connection()` membuka koneksi SQLite dan mengaktifkan `PRAGMA foreign_keys = ON`; `SKEMA_SQL` berisi `CREATE TABLE IF NOT EXISTS`; `init_db()` menjalankan skema lalu memanggil `_isi_data_contoh()` bila tabel `users` kosong.
- `auth.py`: `hash_password()` memakai `hashlib.pbkdf2_hmac` dengan salt acak `secrets.token_hex`; login membandingkan hash memakai `hmac.compare_digest`; `_baris_ke_user()` menyembunyikan hash dan salt.
- `ui.py`: `tombol()` membuat `tk.Label` berwarna dan memberi binding klik/hover; `area_scroll()` memakai `tk.Canvas` + `ttk.Scrollbar` dan mengatur `scrollregion`; `tabel()` membuat `Treeview`.
- `app.py`: `BioskopApp` menyimpan `self.user`, method `clear()` menghancurkan widget lama; method `show_*` mengimpor view secara lokal agar tidak circular import; `pastikan_login()` menjaga halaman.
- `view_auth.py`: form login/registrasi; tombol Enter terhubung ke fungsi masuk/daftar.
- `main.py`: membuat `tk.Tk()`, `BioskopApp(root)`, lalu `app.run()` yang memanggil `mainloop()`.

**Fadil - film, studio, jadwal, dan tampilannya**

- `film.py`: `_validasi_film()` memeriksa judul, genre, durasi, rating; `add_film`, `update_film`, `delete_film` menjalankan SQL; `cari_film` menyusun kondisi `LOWER(judul) LIKE ?` dan genre secara dinamis.
- `jadwal.py`: `_nomor_kursi(baris, kolom)` membuat daftar A1.. dengan `chr(65 + i)`; `tambah_jadwal` memakai satu transaksi untuk insert jadwal dan `executemany` kursi; `update_jadwal`/`hapus_jadwal` menolak bila ada pemesanan.
- `view_film.py`: dashboard memakai `grid()` 2 kolom di dalam area scroll; `_kartu_film()` menaruh poster dengan `place()` dan info di kanan; `lambda fid=f["id"]` mengikat id pada tombol; halaman admin memakai form grid, Treeview, dan konfirmasi `askyesno`.

**Ilham - mesin pemesanan dan checkout**

- `tiket.py`: `hitung_ringkasan()` menghitung subtotal, diskon promo, pajak `(subtotal - diskon) * 10 // 100`, total; `buat_pemesanan()` memakai `BEGIN IMMEDIATE`, mengecek ulang kursi dengan `IN (...)`, memvalidasi Tunai/QRIS/Debit, memanggil `promo.pakai_promo(koneksi, ...)` dalam transaksi yang sama, membuat kode booking dengan `secrets.token_hex(3)`, lalu `commit` atau `rollback`.
- `view_booking.py`: peta kursi dibuat dari `baris x kolom`; `terpilih` menyimpan pilihan; label kursi diwarnai ulang lewat `perbarui()`; checkout menghitung ulang total saat promo diterapkan/dihapus; `konfirmasi()` memanggil `tiket.buat_pemesanan()`; `teks_struk()` menyusun struk untuk layar dan file `.txt`.

**Raka - riwayat dan pembatalan**

- `riwayat.py`: `_SQL_RIWAYAT` menggabungkan `pemesanan`, `users`, `jadwal`, `film`, `studio`, dan subquery `GROUP_CONCAT` untuk kursi; `cari_kode_booking` menambahkan filter `user_id` bila bukan admin; `batalkan_pemesanan` memakai transaksi atomik untuk update status, mengembalikan kursi dengan `IN (...)`, dan mengurangi `promo.terpakai` dengan `CASE WHEN`.
- `view_riwayat.py`: `muat()` mengisi Treeview dari `riwayat_user` atau `riwayat_semua`; `saat_pilih()` mengisi panel detail; `batalkan()` meminta konfirmasi lalu memanggil service dan memuat ulang tabel.

**Shohib - promo dan laporan**

- `promo.py`: `_validasi_promo()` merapikan kode dan memeriksa tipe, nilai, minimal belanja, kuota, aktif, kadaluarsa; `hitung_diskon()` memakai `(subtotal * nilai) // 100` untuk persen dan `min(nilai, subtotal)` untuk nominal; `pakai_promo()` memakai UPDATE bersyarat agar kuota tidak terlampaui.
- `laporan.py`: `_filter_tanggal()` menyusun klausa `>=` dan `<=` dengan parameter; `ringkasan_pendapatan()` memakai `COUNT`, `SUM`, `COALESCE`; `okupansi_jadwal()` memakai `LEFT JOIN` dan `CASE WHEN`; `film_terpopuler()` memakai `GROUP BY` dan `ORDER BY`.
- `view_admin.py`: form promo memakai grid dan combo; `terapkan()` pada laporan memvalidasi tanggal dengan `datetime.strptime`; ringkasan ditampilkan dalam 5 kartu; 3 tabel laporan ditaruh di area scroll.

### A.3 Cuplikan Rumus Penting

```
subtotal = harga_satuan * jumlah_tiket
diskon   = subtotal * nilai // 100          (tipe persen)
diskon   = min(nilai, subtotal)            (tipe nominal)
pajak    = (subtotal - diskon) * 10 // 100
total    = subtotal - diskon + pajak
kembalian = uang_bayar - total             (Tunai)
```

---

# LAMPIRAN B - ANTISIPASI PERTANYAAN DOSEN

**T: Kenapa memakai SQLite, bukan MySQL?**
J: SQLite sudah bawaan Python dan tidak butuh server. Untuk aplikasi desktop satu pengguna, SQLite cukup, cepat, dan datanya tetap tersimpan permanen dalam file `.db`.

**T: Apa fungsi `row_factory = sqlite3.Row`?**
J: Agar hasil query bisa diakses dengan nama kolom, misalnya `baris["judul"]`, bukan hanya nomor indeks.

**T: Kenapa password di-hash dan diberi salt?**
J: Agar password asli tidak tersimpan di database. Salt acak membuat dua password sama menghasilkan hash berbeda, dan PBKDF2 membuat proses menebak password menjadi lambat.

**T: Apa itu transaksi atomik dan kenapa dipakai saat booking?**
J: Transaksi atomik memastikan semua langkah berhasil atau semua dibatalkan. Saat booking, insert pemesanan, detail, update kursi, dan kuota promo harus terjadi bersamaan. Jika satu gagal, `rollback()` membatalkan semuanya sehingga tidak ada kursi terkunci tanpa transaksi.

**T: Bagaimana mencegah dua orang memesan kursi yang sama?**
J: Ada dua lapis pengaman. Pertama, tampilan menandai kursi berstatus dipesan. Kedua, di database, `buat_pemesanan()` mengecek ulang status kursi di dalam `BEGIN IMMEDIATE` dan UPDATE kursi hanya berhasil bila status masih `tersedia` (`rowcount = 1`). Jika gagal, transaksi di-rollback.

**T: Kenapa PPN dihitung setelah diskon?**
J: Karena dasar pengenaan pajak adalah harga setelah potongan. Rumusnya `pajak = (subtotal - diskon) * 10 // 100`.

**T: Apa bedanya promo persen dan nominal?**
J: Promo persen menghitung `subtotal * nilai // 100` (dibulatkan ke bawah ke rupiah). Promo nominal memotong sebesar nilai, tetapi tidak boleh melebihi subtotal.

**T: Bagaimana kuota promo dicegah terlampaui?**
J: `pakai_promo()` menjalankan `UPDATE promo SET terpakai = terpakai + 1 WHERE kode = ? AND aktif = 1 AND (kuota IS NULL OR terpakai < kuota)`. Jika tidak ada baris yang berubah, berarti kuota habis atau promo tidak aktif.

**T: Kenapa tombol memakai `tk.Label`, bukan `tk.Button`?**
J: Di macOS (tema aqua), `tk.Button` mengabaikan warna latar sehingga tampil putih dan teks putih tidak terbaca. `tk.Label` menghormati warna `bg` dan `fg`; agar bisa diklik, diberi binding `<Button-1>` serta hover `<Enter>` dan `<Leave>`.

**T: Kenapa view tidak saling import?**
J: Untuk mencegah circular import dan menjaga modularisasi. `app.py` menjadi router yang mengimpor view saat halaman dipanggil.

**T: Apa fungsi `PRAGMA foreign_keys = ON`?**
J: Mengaktifkan penegakan foreign key di SQLite. Tanpa ini, relasi antar tabel tidak dijaga oleh database.

**T: Apa fungsi `ON DELETE CASCADE` pada `kursi`?**
J: Jika jadwal dihapus, semua kursi milik jadwal tersebut otomatis ikut terhapus sehingga tidak ada kursi yatim.

**T: Mengapa film yang punya jadwal tidak bisa dihapus?**
J: Agar data jadwal, kursi, dan riwayat transaksi tidak kehilangan induknya. Pengguna harus menghapus jadwal terlebih dahulu.

**T: Bagaimana laporan menghitung pendapatan?**
J: `laporan.py` memakai `SUM(total_bayar)` dengan filter `status = 'aktif'`, `COUNT(*)`, `GROUP BY date(tanggal_pesan)`, serta filter tanggal opsional dengan parameter `?`.

**T: Apa itu `BEGIN IMMEDIATE`?**
J: Perintah untuk memulai transaksi dan langsung mengambil kunci tulis database, sehingga transaksi lain menunggu dan tidak terjadi benturan penulisan.

**T: Bagaimana cara menjalankan test dan kenapa database asli aman?**
J: Jalankan `python3.12 -m unittest discover -s tests -t . -v`. Test mengatur environment variable `BIOSKOP_DB` ke file sementara, sehingga `get_connection()` memakai database sementara dan `data/bioskop.db` tidak tersentuh.

**T: Kenapa harus `python3.12` di macOS?**
J: `python3` bawaan macOS memakai Tk lama yang dapat menampilkan jendela kosong di Apple Silicon. Python 3.12 dari Homebrew memakai Tk modern sehingga tampilan muncul normal.

**T: Apa fungsi `init_db()` dan kapan dipanggil?**
J: Membuat seluruh tabel bila belum ada dan mengisi data contoh bila database kosong. Dipanggil di konstruktor `BioskopApp` saat aplikasi pertama dijalankan.

---

# LAMPIRAN C - KAMUS ISTILAH

| Istilah | Arti |
|---|---|
| GUI | Antarmuka grafis (jendela, tombol, tabel, dsb.) |
| Database | Tempat penyimpanan data secara terstruktur |
| Tabel | Kumpulan data berbentuk baris dan kolom |
| Query | Perintah SQL untuk mengakses atau mengubah data |
| CRUD | Create, Read, Update, Delete |
| Primary Key | Kolom yang unik mengidentifikasi setiap baris |
| Foreign Key | Kolom yang merujuk ke primary key tabel lain |
| UNIQUE | Aturan agar nilai kolom tidak boleh kembar |
| CHECK | Aturan batasan nilai kolom |
| JOIN | Menggabungkan data dari beberapa tabel |
| GROUP BY | Mengelompokkan baris untuk agregasi |
| Agregasi | Fungsi seperti COUNT, SUM untuk meringkas data |
| Transaksi | Sekumpulan perintah yang harus berhasil semua atau batal semua |
| Commit | Menyimpan perubahan transaksi secara permanen |
| Rollback | Membatalkan perubahan transaksi |
| Hash | Hasil transformasi satu arah dari password |
| Salt | Nilai acak yang ditambahkan sebelum hashing |
| Modularisasi | Memecah program menjadi beberapa file/modul |
| Method | Fungsi yang berada di dalam class |
| Callback | Fungsi yang dipanggil saat event terjadi (klik, Enter) |
| Binding | Menghubungkan event (klik/ketik) dengan fungsi |
| Smoke Test | Test cepat untuk memastikan semua halaman bisa dirender |
| Refund simulasi | Pengembalian dana tiruan dalam aplikasi, bukan uang nyata |
