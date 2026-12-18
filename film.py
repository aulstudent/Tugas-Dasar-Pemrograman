"""
film.py
=======
MODUL MASTER DATA FILM (CRUD: Create, Read, Update, Delete).

Isi:
- get_all_films()        -> daftar semua film
- get_film_by_id(id)     -> satu film atau None
- cari_film(keyword, genre) -> pencarian judul + filter genre
- get_genres()           -> daftar genre unik (untuk dropdown)
- add_film(), update_film(), delete_film()

ATURAN PENTING:
- Film yang masih punya JADWAL tidak boleh dihapus (hapus jadwal dulu).
- Film yang sudah punya RIWAYAT PEMESANAN juga tidak boleh dihapus agar
  laporan/riwayat transaksi tidak rusak.
- Harga tidak disimpan di film, melainkan di JADWAL (satu film bisa tampil
  di beberapa jadwal/studio dengan harga berbeda).

PIC: Fadil (master data film)
"""

from database import get_connection
from errors import FilmError


def get_all_films():
    """Mengambil semua film, diurutkan berdasarkan id."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute("SELECT * FROM film ORDER BY id").fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def get_film_by_id(film_id):
    """Mengambil satu film berdasarkan id; None jika tidak ada."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT * FROM film WHERE id = ?", (film_id,)).fetchone()
    finally:
        koneksi.close()
    return dict(baris) if baris else None


def cari_film(keyword="", genre=None):
    """
    Mencari film berdasarkan potongan judul (tidak peka huruf besar/kecil)
    dan/atau genre. Genre None / kosong / "Semua" berarti semua genre.
    """
    sql = "SELECT * FROM film WHERE 1 = 1"
    parameter = []

    keyword = (keyword or "").strip().lower()
    if keyword:
        sql += " AND LOWER(judul) LIKE ?"
        parameter.append(f"%{keyword}%")

    if genre and genre != "Semua":
        sql += " AND LOWER(genre) = ?"
        parameter.append(genre.strip().lower())

    sql += " ORDER BY id"
    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def get_genres():
    """Daftar genre unik yang ada di database (diurutkan alfabetis)."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT DISTINCT genre FROM film ORDER BY genre").fetchall()
    finally:
        koneksi.close()
    return [b["genre"] for b in baris]


def _validasi_film(judul, genre, durasi, rating, sinopsis):
    """Memeriksa & merapikan input film. Melempar FilmError jika tidak valid."""
    judul = (judul or "").strip()
    genre = (genre or "").strip()
    sinopsis = (sinopsis or "").strip()

    if not judul:
        raise FilmError("Judul film wajib diisi.")
    if not genre:
        raise FilmError("Genre wajib diisi.")
    try:
        durasi = int(durasi)
    except (TypeError, ValueError):
        raise FilmError("Durasi harus berupa angka bulat (menit).")
    if durasi <= 0:
        raise FilmError("Durasi harus lebih dari 0 menit.")
    try:
        rating = float(rating)
    except (TypeError, ValueError):
        raise FilmError("Rating harus berupa angka (0 - 10).")
    if not (0 <= rating <= 10):
        raise FilmError("Rating harus di antara 0 dan 10.")
    return judul, genre, durasi, rating, sinopsis


def add_film(judul, genre, durasi, rating, sinopsis=""):
    """Menambah film baru. Mengembalikan id film yang dibuat."""
    judul, genre, durasi, rating, sinopsis = _validasi_film(
        judul, genre, durasi, rating, sinopsis)
    koneksi = get_connection()
    try:
        kursor = koneksi.execute(
            "INSERT INTO film (judul, genre, durasi, rating, sinopsis) "
            "VALUES (?, ?, ?, ?, ?)",
            (judul, genre, durasi, rating, sinopsis))
        koneksi.commit()
        return kursor.lastrowid
    finally:
        koneksi.close()


def update_film(film_id, judul, genre, durasi, rating, sinopsis=""):
    """Mengubah data film yang sudah ada. Melempar FilmError jika id tidak ada."""
    if get_film_by_id(film_id) is None:
        raise FilmError("Film tidak ditemukan.")
    judul, genre, durasi, rating, sinopsis = _validasi_film(
        judul, genre, durasi, rating, sinopsis)
    koneksi = get_connection()
    try:
        koneksi.execute(
            "UPDATE film SET judul=?, genre=?, durasi=?, rating=?, sinopsis=? "
            "WHERE id=?",
            (judul, genre, durasi, rating, sinopsis, film_id))
        koneksi.commit()
    finally:
        koneksi.close()


def delete_film(film_id):
    """
    Menghapus film HANYA jika belum punya jadwal dan riwayat pemesanan.
    (Kursi terikat ke jadwal, bukan langsung ke film.)
    """
    koneksi = get_connection()
    try:
        if koneksi.execute(
                "SELECT id FROM film WHERE id=?", (film_id,)).fetchone() is None:
            raise FilmError("Film tidak ditemukan.")

        jumlah_jadwal = koneksi.execute(
            "SELECT COUNT(*) FROM jadwal WHERE film_id=?", (film_id,)).fetchone()[0]
        if jumlah_jadwal > 0:
            raise FilmError(
                "Film masih memiliki jadwal tayang. Hapus jadwalnya terlebih dahulu.")

        koneksi.execute("DELETE FROM film WHERE id=?", (film_id,))
        koneksi.commit()
    finally:
        koneksi.close()
