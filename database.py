"""
database.py
===========
FONDASI DATABASE (SQLite) aplikasi CINEMA XXI.

Isi file ini:
1. get_db_path()      -> menentukan lokasi file database.
2. get_connection()   -> membuka koneksi + mengaktifkan foreign key.
3. init_db()          -> membuat seluruh tabel + mengisi data contoh (seed).
4. _isi_data_contoh() -> data awal: user, studio, film, jadwal, kursi, promo.

=== KONSEP PENTING ===
- SQLite menyimpan seluruh database dalam SATU file (.db).
- FOREIGN KEY = relasi antar tabel; harus diaktifkan dengan
  `PRAGMA foreign_keys = ON` di setiap koneksi.
- ON DELETE CASCADE = jika baris induk dihapus, baris anak otomatis dihapus
  (contoh: hapus jadwal -> kursi jadwal itu otomatis terhapus).
- CHECK = batasan nilai kolom (contoh: role hanya boleh 'admin'/'pelanggan').
- UNIQUE = nilai tidak boleh kembar (contoh: username, kode_booking).
- Parameter `?` dipakai untuk menyisipkan nilai dengan aman (mencegah SQL
  injection), bukan menyambung string SQL langsung.

PIC: Aul (fondasi database & seed)
"""

import os
import sqlite3
from datetime import date, datetime, timedelta

# Lokasi default file database: <folder proyek>/data/bioskop.db
_PATH_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "data", "bioskop.db")


def get_db_path():
    """
    Mengembalikan lokasi file database.

    Jika environment variable BIOSKOP_DB di-set (dipakai saat UNIT TEST),
    maka file itulah yang dipakai. Dengan begitu test memakai database
    sementara dan tidak merusak data asli.
    """
    return os.environ.get("BIOSKOP_DB") or _PATH_DEFAULT


def get_connection():
    """
    Membuka koneksi ke SQLite.

    - row_factory = sqlite3.Row -> hasil query bisa diakses lewat nama kolom:
      `baris["judul"]` (lebih jelas daripada `baris[1]`).
    - PRAGMA foreign_keys = ON -> relasi/foreign key benar-benar dijaga.
    - PRAGMA busy_timeout -> jika database sedang dipakai koneksi lain,
      tunggu sebentar daripada langsung error "database is locked".
    """
    path = get_db_path()
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    koneksi = sqlite3.connect(path, timeout=10)
    koneksi.row_factory = sqlite3.Row
    koneksi.execute("PRAGMA foreign_keys = ON")
    koneksi.execute("PRAGMA busy_timeout = 5000")
    return koneksi


# ---------------------------------------------------------------------------
# SKEMA: daftar perintah CREATE TABLE. Ditulis satu string agar mudah dibaca.
# Urutan tabel penting: tabel yang direferensikan (film, studio, users, jadwal,
# promo) harus dibuat SEBELUM tabel yang mereferensikannya (jadwal, kursi,
# pemesanan, detail_pemesanan).
# ---------------------------------------------------------------------------
SKEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nama          TEXT NOT NULL,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'pelanggan'
                  CHECK (role IN ('admin', 'pelanggan')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS film (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    judul     TEXT NOT NULL,
    genre     TEXT NOT NULL,
    durasi    INTEGER NOT NULL CHECK (durasi > 0),
    rating    REAL NOT NULL DEFAULT 0 CHECK (rating >= 0 AND rating <= 10),
    sinopsis  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS studio (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nama  TEXT NOT NULL UNIQUE,
    baris INTEGER NOT NULL CHECK (baris BETWEEN 1 AND 26),
    kolom INTEGER NOT NULL CHECK (kolom BETWEEN 1 AND 20)
);

CREATE TABLE IF NOT EXISTS jadwal (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    film_id   INTEGER NOT NULL REFERENCES film(id),
    studio_id INTEGER NOT NULL REFERENCES studio(id),
    tanggal   TEXT NOT NULL,              -- format YYYY-MM-DD
    jam       TEXT NOT NULL,              -- format HH:MM
    harga     INTEGER NOT NULL CHECK (harga > 0),
    UNIQUE (studio_id, tanggal, jam)      -- satu studio tidak bisa dipakai 2x di waktu sama
);

CREATE TABLE IF NOT EXISTS kursi (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    jadwal_id   INTEGER NOT NULL REFERENCES jadwal(id) ON DELETE CASCADE,
    nomor_kursi TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'tersedia'
                CHECK (status IN ('tersedia', 'dipesan')),
    UNIQUE (jadwal_id, nomor_kursi)
);

CREATE TABLE IF NOT EXISTS promo (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    kode            TEXT NOT NULL UNIQUE,
    tipe            TEXT NOT NULL CHECK (tipe IN ('persen', 'nominal')),
    nilai           INTEGER NOT NULL CHECK (nilai > 0),
    minimal_belanja INTEGER NOT NULL DEFAULT 0,
    kuota           INTEGER,              -- NULL = tanpa batas
    terpakai        INTEGER NOT NULL DEFAULT 0,
    aktif           INTEGER NOT NULL DEFAULT 1,
    kadaluarsa      TEXT                  -- YYYY-MM-DD, NULL = tidak kadaluarsa
);

CREATE TABLE IF NOT EXISTS pemesanan (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_booking  TEXT NOT NULL UNIQUE,
    user_id       INTEGER NOT NULL REFERENCES users(id),
    jadwal_id     INTEGER NOT NULL REFERENCES jadwal(id),
    tanggal_pesan TEXT NOT NULL,
    jumlah_tiket  INTEGER NOT NULL CHECK (jumlah_tiket > 0),
    subtotal      INTEGER NOT NULL,
    kode_promo    TEXT,
    diskon        INTEGER NOT NULL DEFAULT 0,
    pajak         INTEGER NOT NULL DEFAULT 0,
    total_bayar   INTEGER NOT NULL,
    uang_bayar    INTEGER NOT NULL,
    kembalian     INTEGER NOT NULL DEFAULT 0,
    metode_bayar  TEXT NOT NULL CHECK (metode_bayar IN ('Tunai', 'QRIS', 'Debit')),
    status        TEXT NOT NULL DEFAULT 'aktif'
                  CHECK (status IN ('aktif', 'dibatalkan')),
    waktu_batal   TEXT
);

CREATE TABLE IF NOT EXISTS detail_pemesanan (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    pemesanan_id  INTEGER NOT NULL REFERENCES pemesanan(id) ON DELETE CASCADE,
    nomor_kursi   TEXT NOT NULL,
    harga_satuan  INTEGER NOT NULL
);
"""


def _nomor_kursi(baris, kolom):
    """
    Membuat daftar nomor kursi untuk studio.
    Contoh: baris=2, kolom=3 -> ['A1','A2','A3','B1','B2','B3'].
    chr(65) = 'A', chr(66) = 'B', dst.
    """
    hasil = []
    for i in range(baris):
        huruf = chr(65 + i)
        for nomor in range(1, kolom + 1):
            hasil.append(f"{huruf}{nomor}")
    return hasil


def _isi_data_contoh(koneksi):
    """Mengisi data awal (seed) saat database masih kosong."""
    from auth import hash_password  # import lokal agar tidak circular import

    kursor = koneksi.cursor()
    sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    hari_ini = date.today()

    # ---- 1. Users: 1 admin + 5 pelanggan demo (anggota tim) ----
    for nama, username, sandi, role in [
        ("Administrator", "admin", "admin123", "admin"),
        ("Aul", "aul", "aul123", "pelanggan"),
        ("Shohib", "shohib", "shohib123", "pelanggan"),
        ("Ilham", "ilham", "ilham123", "pelanggan"),
        ("Fadil", "fadil", "fadil123", "pelanggan"),
        ("Raka", "raka", "raka123", "pelanggan"),
    ]:
        h, s = hash_password(sandi)
        kursor.execute(
            "INSERT INTO users (nama, username, password_hash, salt, role, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)", (nama, username, h, s, role, sekarang))

    # ---- 2. Studio: 2 studio dengan ukuran kursi berbeda ----
    studio_contoh = [("Studio 1", 6, 6), ("Studio 2", 5, 8)]
    kursor.executemany("INSERT INTO studio (nama, baris, kolom) VALUES (?, ?, ?)",
                       studio_contoh)

    # ---- 3. Film: 4 judul contoh (id 1..4 agar cocok dengan poster lama) ----
    film_contoh = [
        ("Avengers: Endgame", "Action", 181, 8.4,
         "Para pahlawan superhero berusaha membalikkan kehancuran akibat batu infinity."),
        ("Spider-Man: No Way Home", "Action", 148, 8.2,
         "Identitas Peter Parker terbongkar dan ia meminta bantuan Doctor Strange."),
        ("Frozen II", "Animation", 103, 7.2,
         "Elsa dan Anna berpetualang mencari asal-usul kekuatan Elsa."),
        ("The Conjuring", "Horror", 112, 7.3,
         "Pasangan paranormal menyelidiki teror di sebuah rumah tua."),
    ]
    kursor.executemany(
        "INSERT INTO film (judul, genre, durasi, rating, sinopsis) "
        "VALUES (?, ?, ?, ?, ?)", film_contoh)

    # ---- 4. Jadwal tayang + kursi otomatis untuk setiap jadwal ----
    # Format tuple: (film_id, studio_id, selisih_hari, jam, harga)
    jadwal_contoh = [
        (1, 1, 0, "19:00", 50000),
        (1, 2, 1, "21:00", 60000),
        (2, 1, 1, "19:00", 45000),
        (3, 1, 0, "14:00", 40000),
        (3, 2, 1, "14:00", 45000),
        (4, 2, 0, "22:00", 42000),
        (4, 1, 2, "21:00", 42000),
    ]
    for film_id, studio_id, offset, jam, harga in jadwal_contoh:
        tanggal = (hari_ini + timedelta(days=offset)).strftime("%Y-%m-%d")
        kursor.execute(
            "INSERT INTO jadwal (film_id, studio_id, tanggal, jam, harga) "
            "VALUES (?, ?, ?, ?, ?)", (film_id, studio_id, tanggal, jam, harga))
        jadwal_id = kursor.lastrowid

        # Ambil ukuran studio untuk membuat kursi yang sesuai.
        baris, kolom = kursor.execute(
            "SELECT baris, kolom FROM studio WHERE id = ?", (studio_id,)).fetchone()
        daftar_kursi = [(jadwal_id, nomor) for nomor in _nomor_kursi(baris, kolom)]
        kursor.executemany(
            "INSERT INTO kursi (jadwal_id, nomor_kursi) VALUES (?, ?)", daftar_kursi)

    # ---- 5. Promo contoh ----
    kadaluarsa = (hari_ini + timedelta(days=30)).strftime("%Y-%m-%d")
    kursor.executemany(
        "INSERT INTO promo (kode, tipe, nilai, minimal_belanja, kuota, aktif, kadaluarsa) "
        "VALUES (?, ?, ?, ?, ?, 1, ?)",
        [
            ("HEMAT10", "persen", 10, 50000, 50, kadaluarsa),
            ("POTONGAN5000", "nominal", 5000, 40000, 20, kadaluarsa),
        ])


def init_db():
    """
    Membuat seluruh tabel (bila belum ada) lalu mengisi data contoh bila
    tabel users masih kosong.

    Memakai "CREATE TABLE IF NOT EXISTS", jadi aman dipanggil berulang kali:
    data yang sudah ada tidak terhapus.
    """
    koneksi = get_connection()
    try:
        koneksi.executescript(SKEMA_SQL)  # jalankan semua CREATE TABLE
        jumlah_user = koneksi.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if jumlah_user == 0:
            _isi_data_contoh(koneksi)
        koneksi.commit()
    finally:
        koneksi.close()
