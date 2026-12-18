"""
riwayat.py
==========
MODUL RIWAYAT PEMESANAN & PEMBATALAN (refund simulasi).

Isi:
- riwayat_user(user_id)      -> riwayat milik satu pelanggan
- riwayat_semua()            -> semua riwayat (khusus admin)
- cari_kode_booking(kode, user_id=None) -> mencari transaksi via kode booking
- batalkan_pemesanan(id, user_id, admin=False) -> pembatalan + refund

=== LOGIKA PEMBATALAN (ATOMIK) ===
1. BEGIN IMMEDIATE.
2. Ambil pemesanan; pastikan ada, milik user (atau admin), dan status 'aktif'.
   Pemesanan yang sudah dibatalkan TIDAK bisa dibatalkan dua kali.
3. Ubah status pemesanan -> 'dibatalkan' + isi waktu_batal.
4. Kembalikan semua kursi pesanan itu menjadi 'tersedia' (bisa dipesan orang lain).
5. Jika pesanan memakai promo, kurangi promo.terpakai sebanyak 1 (minimal 0).
6. COMMIT. Error di tengah jalan -> ROLLBACK.
Refund bersifat SIMULASI: sebesar total_bayar yang tercatat.

PIC: Raka (riwayat, pencarian kode booking, pembatalan)
"""

import sqlite3
from datetime import datetime

from database import get_connection
from errors import AppError, BookingError

# Query dasar riwayat: menggabungkan pemesanan dengan user, jadwal, film, studio.
# Subquery GROUP_CONCAT menggabungkan nomor kursi menjadi teks "A1, A2".
_SQL_RIWAYAT = """
    SELECT p.id, p.kode_booking, p.user_id, p.jadwal_id, p.tanggal_pesan,
           p.jumlah_tiket, p.subtotal, p.kode_promo, p.diskon, p.pajak,
           p.total_bayar, p.uang_bayar, p.kembalian, p.metode_bayar, p.status,
           p.waktu_batal, u.nama AS nama_user, u.username,
           f.judul, f.genre, j.tanggal AS tanggal_tayang, j.jam,
           j.harga AS harga_satuan, s.nama AS studio,
           (SELECT GROUP_CONCAT(d.nomor_kursi, ', ')
              FROM detail_pemesanan d WHERE d.pemesanan_id = p.id) AS kursi
    FROM pemesanan p
    JOIN users u  ON p.user_id = u.id
    JOIN jadwal j ON p.jadwal_id = j.id
    JOIN film f   ON j.film_id = f.id
    JOIN studio s ON j.studio_id = s.id
"""


def riwayat_user(user_id):
    """Riwayat pemesanan milik satu user (terbaru di atas)."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            _SQL_RIWAYAT + " WHERE p.user_id = ? ORDER BY p.id DESC",
            (user_id,)).fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def riwayat_semua():
    """Seluruh riwayat pemesanan semua user (untuk halaman admin)."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(_SQL_RIWAYAT + " ORDER BY p.id DESC").fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def cari_kode_booking(kode, user_id=None):
    """
    Mencari satu pemesanan berdasarkan kode booking (tidak peka huruf besar/kecil).

    - user_id=None  -> pencarian bebas (dipakai admin).
    - user_id diisi -> hanya dicari di antara pemesanan milik user tersebut,
      sehingga pelanggan tidak bisa melihat pesanan orang lain lewat kodenya.

    Mengembalikan dict berisi kolom pemesanan + field `kursi` berupa LIST
    nomor kursi (contoh ['B1','B2']), atau None jika tidak ditemukan.
    """
    kode = (str(kode) if kode is not None else "").strip().upper()
    if not kode:
        return None

    sql = _SQL_RIWAYAT + " WHERE p.kode_booking = ?"
    parameter = [kode]
    if user_id is not None:
        sql += " AND p.user_id = ?"
        parameter.append(user_id)

    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchone()
        if baris is None:
            return None
        data = dict(baris)
        data["kursi"] = [
            b["nomor_kursi"] for b in koneksi.execute(
                "SELECT nomor_kursi FROM detail_pemesanan "
                "WHERE pemesanan_id = ? ORDER BY id", (data["id"],)).fetchall()]
        return data
    finally:
        koneksi.close()


def batalkan_pemesanan(pemesanan_id, user_id=None, admin=False):
    """
    Membatalkan pemesanan aktif secara ATOMIK.

    Aturan:
    - Hanya pemilik pemesanan atau admin yang boleh membatalkan.
    - Hanya pemesanan berstatus 'aktif' yang bisa dibatalkan.
    - Kursi dikembalikan menjadi 'tersedia' dan kuota promo dikembalikan.

    Mengembalikan dict: {id, kode_booking, status, refund, kursi}.
    """
    koneksi = get_connection()
    try:
        koneksi.execute("BEGIN IMMEDIATE")

        pesanan = koneksi.execute(
            "SELECT * FROM pemesanan WHERE id = ?", (pemesanan_id,)).fetchone()
        if pesanan is None:
            raise BookingError("Pemesanan tidak ditemukan.")
        if not admin and pesanan["user_id"] != user_id:
            raise BookingError("Anda tidak boleh membatalkan pesanan milik orang lain.")
        if pesanan["status"] != "aktif":
            raise BookingError("Pemesanan ini sudah dibatalkan.")

        daftar_kursi = [
            b["nomor_kursi"] for b in koneksi.execute(
                "SELECT nomor_kursi FROM detail_pemesanan "
                "WHERE pemesanan_id = ? ORDER BY id", (pemesanan_id,)).fetchall()]

        waktu_batal = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        koneksi.execute(
            "UPDATE pemesanan SET status = 'dibatalkan', waktu_batal = ? "
            "WHERE id = ?", (waktu_batal, pemesanan_id))

        # Kembalikan kursi milik jadwal tersebut menjadi tersedia.
        if daftar_kursi:
            tanda = ",".join("?" * len(daftar_kursi))
            koneksi.execute(
                f"UPDATE kursi SET status = 'tersedia' "
                f"WHERE jadwal_id = ? AND nomor_kursi IN ({tanda})",
                [pesanan["jadwal_id"], *daftar_kursi])

        # Kembalikan kuota promo yang sempat terpakai (tidak sampai negatif).
        if pesanan["kode_promo"]:
            koneksi.execute(
                "UPDATE promo SET terpakai = CASE WHEN terpakai > 0 "
                "THEN terpakai - 1 ELSE 0 END WHERE kode = ?",
                (pesanan["kode_promo"],))

        koneksi.commit()
        return {
            "id": pesanan["id"],
            "kode_booking": pesanan["kode_booking"],
            "status": "dibatalkan",
            "refund": pesanan["total_bayar"],
            "kursi": daftar_kursi,
        }
    except AppError:
        koneksi.rollback()
        raise
    except sqlite3.Error as e:
        koneksi.rollback()
        raise BookingError(f"Gagal membatalkan pemesanan: {e}") from e
    finally:
        koneksi.close()
