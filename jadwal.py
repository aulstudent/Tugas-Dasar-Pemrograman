"""
jadwal.py
=========
MODUL MASTER DATA STUDIO & JADWAL TAYANG.

Isi:
- Studio: tambah_studio, get_all_studio, get_studio_by_id, update_studio,
          hapus_studio, hitung_kapasitas.
- Jadwal: tambah_jadwal, get_all_jadwal, get_jadwal_by_id, update_jadwal,
          hapus_jadwal.

=== LOGIKA PENTING ===
1. Saat jadwal dibuat, KURSI untuk jadwal itu otomatis dibuat sesuai ukuran
   studio (baris x kolom). Contoh Studio 1 (6x6) -> 36 kursi A1..F6.
2. Satu studio tidak boleh punya dua jadwal pada tanggal & jam yang sama
   (dijaga oleh pengecekan di kode + UNIQUE constraint di database).
3. Jadwal yang sudah memiliki RIWAYAT PEMESANAN tidak dapat diubah/dihapus
   agar data transaksi lama tetap konsisten.
4. Ukuran studio (baris/kolom) tidak dapat diubah jika studio sudah dipakai
   jadwal; begitu juga studio tidak bisa dihapus saat masih dipakai.

PIC: Fadil (master data studio & jadwal)
"""

import sqlite3
from datetime import datetime

from database import get_connection
from errors import JadwalError


# ============================ BAGIAN STUDIO ============================

def _teks_wajib(nilai, pesan):
    hasil = (str(nilai) if nilai is not None else "").strip()
    if not hasil:
        raise JadwalError(pesan)
    return hasil


def _angka(nilai, pesan):
    try:
        return int(str(nilai).strip())
    except (TypeError, ValueError):
        raise JadwalError(pesan)


def _validasi_studio(nama, baris, kolom):
    nama = _teks_wajib(nama, "Nama studio wajib diisi.")
    baris = _angka(baris, "Jumlah baris harus berupa angka.")
    kolom = _angka(kolom, "Jumlah kolom harus berupa angka.")
    if not (1 <= baris <= 26):
        raise JadwalError("Baris harus 1 - 26 (huruf A sampai Z).")
    if not (1 <= kolom <= 20):
        raise JadwalError("Kolom harus 1 - 20.")
    return nama, baris, kolom


def tambah_studio(nama, baris, kolom):
    """Menambah studio baru. Mengembalikan id studio."""
    nama, baris, kolom = _validasi_studio(nama, baris, kolom)
    koneksi = get_connection()
    try:
        kursor = koneksi.execute(
            "INSERT INTO studio (nama, baris, kolom) VALUES (?, ?, ?)",
            (nama, baris, kolom))
        koneksi.commit()
        return kursor.lastrowid
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise JadwalError("Nama studio sudah dipakai.") from e
    finally:
        koneksi.close()


def get_all_studio():
    """Daftar semua studio diurutkan berdasarkan id."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute("SELECT * FROM studio ORDER BY id").fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def get_studio_by_id(studio_id):
    """Satu studio berdasarkan id; None jika tidak ada."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT * FROM studio WHERE id = ?", (studio_id,)).fetchone()
    finally:
        koneksi.close()
    return dict(baris) if baris else None


def hitung_kapasitas(studio_id):
    """Jumlah kursi studio = baris x kolom."""
    studio = get_studio_by_id(studio_id)
    if studio is None:
        raise JadwalError("Studio tidak ditemukan.")
    return studio["baris"] * studio["kolom"]


def update_studio(studio_id, nama, baris, kolom):
    """Mengubah studio. Ukuran tidak boleh diubah bila studio sudah dipakai jadwal."""
    lama = get_studio_by_id(studio_id)
    if lama is None:
        raise JadwalError("Studio tidak ditemukan.")
    nama, baris, kolom = _validasi_studio(nama, baris, kolom)

    koneksi = get_connection()
    try:
        dipakai = koneksi.execute(
            "SELECT COUNT(*) FROM jadwal WHERE studio_id=?", (studio_id,)).fetchone()[0]
        if dipakai > 0 and (baris != lama["baris"] or kolom != lama["kolom"]):
            raise JadwalError(
                "Ukuran studio tidak dapat diubah karena sudah dipakai jadwal.")
        koneksi.execute(
            "UPDATE studio SET nama=?, baris=?, kolom=? WHERE id=?",
            (nama, baris, kolom, studio_id))
        koneksi.commit()
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise JadwalError("Nama studio sudah dipakai.") from e
    finally:
        koneksi.close()


def hapus_studio(studio_id):
    """Menghapus studio hanya jika tidak dipakai oleh jadwal mana pun."""
    if get_studio_by_id(studio_id) is None:
        raise JadwalError("Studio tidak ditemukan.")
    koneksi = get_connection()
    try:
        dipakai = koneksi.execute(
            "SELECT COUNT(*) FROM jadwal WHERE studio_id=?", (studio_id,)).fetchone()[0]
        if dipakai > 0:
            raise JadwalError("Studio masih dipakai jadwal dan tidak dapat dihapus.")
        koneksi.execute("DELETE FROM studio WHERE id=?", (studio_id,))
        koneksi.commit()
    finally:
        koneksi.close()


# ============================ BAGIAN JADWAL ============================

def _parse_tanggal(nilai):
    """Validasi tanggal format YYYY-MM-DD dan kembalikan bentuk normalnya."""
    try:
        return datetime.strptime(str(nilai).strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        raise JadwalError("Tanggal harus valid dengan format YYYY-MM-DD.")


def _parse_jam(nilai):
    """Validasi jam format HH:MM (24 jam) dan kembalikan bentuk normalnya."""
    try:
        return datetime.strptime(str(nilai).strip(), "%H:%M").strftime("%H:%M")
    except (TypeError, ValueError):
        raise JadwalError("Jam harus valid dengan format HH:MM (contoh 19:00).")


def _nomor_kursi(baris, kolom):
    """Membuat daftar nomor kursi: A1..A<kolom>, B1.. dst."""
    return [f"{chr(65 + i)}{nomor}"
            for i in range(baris) for nomor in range(1, kolom + 1)]


def tambah_jadwal(film_id, studio_id, tanggal, jam, harga):
    """
    Menambah jadwal tayang lalu OTOMATIS membuat kursi untuk jadwal tersebut.
    Semua langkah berada dalam SATU transaksi: jika gagal di tengah jalan,
    tidak ada data setengah jadi (rollback).
    """
    try:
        film_id = int(film_id)
        studio_id = int(studio_id)
    except (TypeError, ValueError):
        raise JadwalError("Film dan studio harus dipilih.")
    tanggal = _parse_tanggal(tanggal)
    jam = _parse_jam(jam)
    harga = _angka(harga, "Harga tiket harus berupa angka.")
    if harga <= 0:
        raise JadwalError("Harga tiket harus lebih dari 0.")

    koneksi = get_connection()
    try:
        if koneksi.execute("SELECT id FROM film WHERE id=?", (film_id,)).fetchone() is None:
            raise JadwalError("Film tidak ditemukan.")
        studio = koneksi.execute(
            "SELECT * FROM studio WHERE id=?", (studio_id,)).fetchone()
        if studio is None:
            raise JadwalError("Studio tidak ditemukan.")

        bentrok = koneksi.execute(
            "SELECT id FROM jadwal WHERE studio_id=? AND tanggal=? AND jam=?",
            (studio_id, tanggal, jam)).fetchone()
        if bentrok is not None:
            raise JadwalError(
                "Studio sudah dipakai jadwal lain pada tanggal dan jam tersebut.")

        kursor = koneksi.execute(
            "INSERT INTO jadwal (film_id, studio_id, tanggal, jam, harga) "
            "VALUES (?, ?, ?, ?, ?)", (film_id, studio_id, tanggal, jam, harga))
        jadwal_id = kursor.lastrowid

        # Buat kursi sesuai ukuran studio (contoh 6x6 -> 36 kursi).
        daftar = [(jadwal_id, nomor)
                  for nomor in _nomor_kursi(studio["baris"], studio["kolom"])]
        kursor.executemany(
            "INSERT INTO kursi (jadwal_id, nomor_kursi) VALUES (?, ?)", daftar)

        koneksi.commit()
        return jadwal_id
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise JadwalError("Jadwal bentrok dengan data yang sudah ada.") from e
    except Exception:
        koneksi.rollback()
        raise
    finally:
        koneksi.close()


# Query dasar jadwal + info film/studio + hitungan kursi terjual.
_SQL_JADWAL = """
    SELECT j.id, j.film_id, j.studio_id, j.tanggal, j.jam, j.harga,
           f.judul, f.genre, f.durasi, f.rating, f.sinopsis,
           s.nama AS studio, s.baris, s.kolom,
           (SELECT COUNT(*) FROM kursi k WHERE k.jadwal_id = j.id) AS total_kursi,
           (SELECT COUNT(*) FROM kursi k
             WHERE k.jadwal_id = j.id AND k.status = 'dipesan') AS terjual
    FROM jadwal j
    JOIN film f ON j.film_id = f.id
    JOIN studio s ON j.studio_id = s.id
"""


def _lengkapi_jadwal(baris):
    """dict() + tambahkan kolom hitungan sisa_kursi."""
    data = dict(baris)
    data["sisa_kursi"] = data["total_kursi"] - data["terjual"]
    return data


def get_all_jadwal(film_id=None, tanggal=None):
    """
    Mengambil daftar jadwal (opsional difilter film_id dan/atau tanggal).
    Diurutkan dari tanggal & jam paling awal.
    """
    sql = _SQL_JADWAL + " WHERE 1 = 1"
    parameter = []
    if film_id is not None:
        sql += " AND j.film_id = ?"
        parameter.append(film_id)
    if tanggal:
        try:
            tanggal = datetime.strptime(str(tanggal).strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise JadwalError("Tanggal filter harus valid (YYYY-MM-DD).")
        sql += " AND j.tanggal = ?"
        parameter.append(tanggal)
    sql += " ORDER BY j.tanggal, j.jam, j.id"

    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchall()
    finally:
        koneksi.close()
    return [_lengkapi_jadwal(b) for b in baris]


def get_jadwal_by_id(jadwal_id):
    """Mengambil satu jadwal lengkap dengan info film & studio; None jika tidak ada."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            _SQL_JADWAL + " WHERE j.id = ?", (jadwal_id,)).fetchone()
    finally:
        koneksi.close()
    return _lengkapi_jadwal(baris) if baris else None


def update_jadwal(jadwal_id, tanggal, jam, harga):
    """
    Mengubah tanggal/jam/harga jadwal.
    Ditolak jika jadwal sudah memiliki riwayat pemesanan (agar data transaksi
    lama tidak berubah maknanya).
    """
    lama = get_jadwal_by_id(jadwal_id)
    if lama is None:
        raise JadwalError("Jadwal tidak ditemukan.")
    tanggal = _parse_tanggal(tanggal)
    jam = _parse_jam(jam)
    harga = _angka(harga, "Harga tiket harus berupa angka.")
    if harga <= 0:
        raise JadwalError("Harga tiket harus lebih dari 0.")

    koneksi = get_connection()
    try:
        punya_pesanan = koneksi.execute(
            "SELECT COUNT(*) FROM pemesanan WHERE jadwal_id=?", (jadwal_id,)).fetchone()[0]
        if punya_pesanan > 0:
            raise JadwalError(
                "Jadwal yang sudah memiliki riwayat pemesanan tidak dapat diubah.")

        bentrok = koneksi.execute(
            "SELECT id FROM jadwal WHERE studio_id=? AND tanggal=? AND jam=? AND id<>?",
            (lama["studio_id"], tanggal, jam, jadwal_id)).fetchone()
        if bentrok is not None:
            raise JadwalError(
                "Studio sudah dipakai jadwal lain pada tanggal dan jam tersebut.")

        koneksi.execute(
            "UPDATE jadwal SET tanggal=?, jam=?, harga=? WHERE id=?",
            (tanggal, jam, harga, jadwal_id))
        koneksi.commit()
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise JadwalError("Jadwal bentrok dengan data yang sudah ada.") from e
    finally:
        koneksi.close()


def hapus_jadwal(jadwal_id):
    """Menghapus jadwal (kursi ikut terhapus via ON DELETE CASCADE) bila belum ada pesanan."""
    if get_jadwal_by_id(jadwal_id) is None:
        raise JadwalError("Jadwal tidak ditemukan.")
    koneksi = get_connection()
    try:
        punya_pesanan = koneksi.execute(
            "SELECT COUNT(*) FROM pemesanan WHERE jadwal_id=?", (jadwal_id,)).fetchone()[0]
        if punya_pesanan > 0:
            raise JadwalError(
                "Jadwal tidak dapat dihapus karena memiliki riwayat pemesanan.")
        koneksi.execute("DELETE FROM jadwal WHERE id=?", (jadwal_id,))
        koneksi.commit()
    finally:
        koneksi.close()
