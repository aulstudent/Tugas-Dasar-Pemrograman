========================================================
 SISTEM PEMESANAN TIKET BIOSKOP "CINEMA XXI"
 Proyek Akhir - Dasar Pemrograman (Python + Tkinter + SQLite)
========================================================

CARA MENJALANKAN
----------------
Opsi 1 (Terminal):
    cd tiket_bioskop
    python3.12 main.py

Opsi 2 (macOS):
    klik dua kali file  jalankan.command

CATATAN PENTING (macOS)
-----------------------
Jangan jalankan dengan "python3" bawaan macOS, karena memakai Tk versi lama
yang membuat tampilan kosong di Mac Apple Silicon. Gunakan Python yang punya
Tk modern (8.6+), misalnya:
    brew install python-tk@3.12
lalu jalankan:  python3.12 main.py

Untuk Windows/Linux: cukup "python main.py" dengan Python 3.10+.

AKUN DEMO (hasil seed database)
-------------------------------
    Admin     : admin / admin123

    Pelanggan :
    - Aul    : aul    / aul123
    - Shohib : shohib / shohib123
    - Ilham  : ilham  / ilham123
    - Fadil  : fadil  / fadil123
    - Raka   : raka   / raka123

FITUR APLIKASI
--------------
1. Login & registrasi pelanggan (password di-hash + salt, bukan plaintext).
2. Dashboard film: pencarian judul, filter genre, poster, kartu film.
3. Pilih jadwal tayang, pilih kursi di peta studio (klik untuk memilih).
4. Checkout: kode promo, rincian subtotal/diskon/PPN 10%/total, metode
   Tunai (dengan kembalian) atau QRIS/Debit (bayar pas).
5. Struk pemesanan + simpan ke file .txt.
6. Riwayat pemesanan: pelanggan melihat miliknya, admin melihat semua;
   cari kode booking; batalkan pesanan (kursi & kuota promo dikembalikan,
   refund simulasi).
7. Menu admin: kelola film, studio, jadwal, promo (CRUD), serta laporan
   (ringkasan, pendapatan harian, okupansi jadwal, film terpopuler).
8. Pemesanan bersifat atomik (transaksi database): tidak ada kursi ganda
   dan tidak ada data setengah jadi bila gagal.

STRUKTUR FILE
-------------
main.py             -> titik masuk program (jalankan ini)
app.py              -> kelas BioskopApp: jendela, sesi login, router halaman
ui.py               -> komponen tampilan bersama (tema gelap, tombol, tabel)
view_auth.py        -> halaman login & registrasi
view_film.py        -> dashboard, pilih jadwal, kelola film/studio/jadwal
view_booking.py     -> pilih kursi, checkout, struk
view_riwayat.py     -> riwayat pemesanan & pembatalan
view_admin.py       -> kelola promo & laporan
database.py         -> koneksi SQLite, skema 8 tabel, data contoh (seed)
errors.py           -> kelas error aplikasi (AppError dan turunannya)
auth.py             -> registrasi, login, hashing password PBKDF2 + salt
film.py             -> CRUD & pencarian film
jadwal.py           -> CRUD studio & jadwal (kursi dibuat otomatis)
promo.py            -> CRUD promo, hitung diskon, pakai kuota
tiket.py            -> mesin pemesanan atomik + perhitungan biaya
riwayat.py          -> riwayat, cari kode booking, pembatalan/refund
laporan.py          -> query agregasi laporan & statistik
tests/              -> unit test (unittest) modul backend & smoke test GUI
buat_poster.py      -> generator poster (butuh Pillow, dijalankan sekali)
buat_laporan_docx.py-> mengubah LAPORAN.md menjadi LAPORAN.docx
jalankan.command    -> peluncur untuk macOS
LAPORAN.md / .docx  -> laporan proyek
data/bioskop.db     -> database (dibuat otomatis jika belum ada)
data/posters/       -> gambar poster film

MENJALANKAN TEST
----------------
    python3.12 -m unittest discover -s tests -t . -v
Test memakai database SEMENTARA (environment variable BIOSKOP_DB) sehingga
file data/bioskop.db asli tidak tersentuh.

CATATAN
-------
- Aplikasi TIDAK butuh Pillow saat dijalankan (poster sudah file PNG).
- Pillow hanya perlu bila ingin membuat ulang poster: python3.12 buat_poster.py
- Jika ingin mengembalikan data ke kondisi awal: hapus data/bioskop.db lalu
  jalankan aplikasi (database + seed dibuat ulang otomatis).
- Semua file kode sudah diberi komentar penjelasan sintaks & logika.
- Jangan lupa isi Nama/NIM/Kelas di halaman sampul LAPORAN.docx.

Selamat mengerjakan!
