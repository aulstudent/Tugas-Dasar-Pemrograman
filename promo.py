"""
promo.py
========
MODUL PROMO / DISKON.

Isi:
- get_all_promos(), get_promo_by_kode(kode)
- tambah_promo(), update_promo(), hapus_promo()
- hitung_diskon(kode, subtotal) -> dict rincian diskon (atau PromoError)
- pakai_promo(koneksi, kode) -> menambah kuota terpakai dengan AMAN

=== ATURAN PROMO ===
- tipe 'persen'  : diskon = subtotal x nilai / 100 (dibulatkan ke bawah / integer)
- tipe 'nominal' : diskon = nilai (tidak boleh melebihi subtotal)
- minimal_belanja: subtotal harus >= nilai ini
- kuota NULL = tanpa batas; jika terisi, pemakaian tidak boleh melebihi kuota
- kadaluarsa NULL = tidak kadaluarsa; jika terisi (YYYY-MM-DD), promo hanya
  berlaku sampai tanggal tersebut
- aktif = 1 berlaku, 0 tidak berlaku

=== KENAPA pakai_promo() MENERIMA KONEKSI? ===
Saat booking (tiket.py), penambahan `terpakai` HARUS berada dalam transaksi
yang sama dengan penyimpanan pemesanan. Jika pemesanan gagal/rollback, kuota
promo juga ikut batal. Karena itu fungsi ini memakai koneksi milik pemanggil.

PIC: Shohib (promo & laporan)
"""

import re
import sqlite3
from datetime import datetime

from database import get_connection
from errors import PromoError

POLA_KODE = re.compile(r"^[A-Z0-9]{3,15}$")
TIPE_VALID = ("persen", "nominal")


def _rapikan_kode(kode):
    return (str(kode) if kode is not None else "").strip().upper()


def _validasi_promo(kode, tipe, nilai, minimal_belanja, kuota, aktif, kadaluarsa):
    """Memeriksa semua input promo dan mengembalikan nilai yang sudah rapi."""
    kode = _rapikan_kode(kode)
    if not POLA_KODE.match(kode):
        raise PromoError("Kode promo 3-15 karakter: huruf/angka (contoh HEMAT10).")

    tipe = (str(tipe) if tipe is not None else "").strip().lower()
    if tipe not in TIPE_VALID:
        raise PromoError("Tipe promo harus 'persen' atau 'nominal'.")

    def ke_int(nilai_masuk, pesan, boleh_kosong=False):
        if boleh_kosong and (nilai_masuk is None or str(nilai_masuk).strip() == ""):
            return None
        try:
            return int(str(nilai_masuk).strip())
        except (TypeError, ValueError):
            raise PromoError(pesan)

    nilai = ke_int(nilai, "Nilai promo harus berupa angka.")
    if nilai <= 0:
        raise PromoError("Nilai promo harus lebih dari 0.")
    if tipe == "persen" and nilai > 100:
        raise PromoError("Promo persen tidak boleh lebih dari 100.")

    minimal_belanja = ke_int(minimal_belanja if minimal_belanja is not None else 0,
                             "Minimal belanja harus berupa angka.")
    if minimal_belanja < 0:
        raise PromoError("Minimal belanja tidak boleh negatif.")

    kuota = ke_int(kuota, "Kuota harus berupa angka (atau kosongkan).", True)
    if kuota is not None and kuota <= 0:
        raise PromoError("Kuota harus lebih dari 0 atau kosong.")

    if isinstance(aktif, str):
        aktif = 1 if aktif.strip().lower() in ("1", "true", "ya", "yes") else 0
    else:
        aktif = 1 if aktif else 0

    if kadaluarsa is None or str(kadaluarsa).strip() == "":
        kadaluarsa = None
    else:
        try:
            kadaluarsa = datetime.strptime(
                str(kadaluarsa).strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise PromoError("Tanggal kadaluarsa harus valid (YYYY-MM-DD).")

    return kode, tipe, nilai, minimal_belanja, kuota, aktif, kadaluarsa


def get_all_promos():
    """Daftar semua promo, urut id."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute("SELECT * FROM promo ORDER BY id").fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def get_promo_by_kode(kode):
    """Satu promo berdasarkan kode (tidak peka huruf besar/kecil), atau None."""
    kode = _rapikan_kode(kode)
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT * FROM promo WHERE kode = ?", (kode,)).fetchone()
    finally:
        koneksi.close()
    return dict(baris) if baris else None


def tambah_promo(kode, tipe, nilai, minimal_belanja=0, kuota=None, aktif=1,
                 kadaluarsa=None):
    """Menambah promo baru. Mengembalikan id promo."""
    (kode, tipe, nilai, minimal_belanja, kuota, aktif,
     kadaluarsa) = _validasi_promo(kode, tipe, nilai, minimal_belanja, kuota,
                                   aktif, kadaluarsa)
    koneksi = get_connection()
    try:
        kursor = koneksi.execute(
            "INSERT INTO promo (kode, tipe, nilai, minimal_belanja, kuota, aktif, "
            "kadaluarsa) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kode, tipe, nilai, minimal_belanja, kuota, aktif, kadaluarsa))
        koneksi.commit()
        return kursor.lastrowid
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise PromoError("Kode promo sudah ada.") from e
    finally:
        koneksi.close()


def update_promo(promo_id, kode, tipe, nilai, minimal_belanja=0, kuota=None,
                 aktif=1, kadaluarsa=None):
    """Mengubah data promo (kolom terpakai tidak diubah di sini)."""
    if not promo_id:
        raise PromoError("Promo tidak ditemukan.")
    (kode, tipe, nilai, minimal_belanja, kuota, aktif,
     kadaluarsa) = _validasi_promo(kode, tipe, nilai, minimal_belanja, kuota,
                                   aktif, kadaluarsa)
    koneksi = get_connection()
    try:
        if koneksi.execute("SELECT id FROM promo WHERE id=?",
                           (promo_id,)).fetchone() is None:
            raise PromoError("Promo tidak ditemukan.")
        koneksi.execute(
            "UPDATE promo SET kode=?, tipe=?, nilai=?, minimal_belanja=?, kuota=?, "
            "aktif=?, kadaluarsa=? WHERE id=?",
            (kode, tipe, nilai, minimal_belanja, kuota, aktif, kadaluarsa, promo_id))
        koneksi.commit()
    except sqlite3.IntegrityError as e:
        koneksi.rollback()
        raise PromoError("Kode promo sudah dipakai promo lain.") from e
    finally:
        koneksi.close()


def hapus_promo(promo_id):
    """Menghapus promo. Riwayat pemesanan tetap menyimpan kode promo sebagai teks."""
    koneksi = get_connection()
    try:
        kursor = koneksi.execute("DELETE FROM promo WHERE id=?", (promo_id,))
        koneksi.commit()
        if kursor.rowcount == 0:
            raise PromoError("Promo tidak ditemukan.")
    finally:
        koneksi.close()


def hitung_diskon(kode, subtotal):
    """
    Menghitung diskon untuk sebuah kode promo pada subtotal tertentu.

    Mengembalikan dict:
    {'kode': 'HEMAT10', 'tipe': 'persen', 'nilai': 10, 'diskon': 10000}
    Melempar PromoError bila promo tidak valid / tidak memenuhi syarat.
    """
    kode = _rapikan_kode(kode)
    if not kode:
        raise PromoError("Kode promo tidak boleh kosong.")
    try:
        subtotal = int(subtotal)
    except (TypeError, ValueError):
        raise PromoError("Subtotal tidak valid.")

    data = get_promo_by_kode(kode)
    if data is None:
        raise PromoError("Kode promo tidak ditemukan.")
    if not data["aktif"]:
        raise PromoError("Promo tidak aktif.")
    if data["kadaluarsa"] and datetime.now().strftime("%Y-%m-%d") > data["kadaluarsa"]:
        raise PromoError("Promo sudah kadaluarsa.")
    if subtotal < data["minimal_belanja"]:
        raise PromoError(
            f"Minimal belanja Rp {data['minimal_belanja']:,} untuk memakai promo ini.")
    if data["kuota"] is not None and data["terpakai"] >= data["kuota"]:
        raise PromoError("Kuota promo sudah habis.")

    if data["tipe"] == "persen":
        # // = pembagian bulat (dibulatkan ke bawah ke rupiah terdekat).
        diskon = (subtotal * data["nilai"]) // 100
    else:
        diskon = min(data["nilai"], subtotal)

    return {"kode": data["kode"], "tipe": data["tipe"],
            "nilai": data["nilai"], "diskon": diskon}


def pakai_promo(koneksi, kode):
    """
    Menambah kolom `terpakai` sebanyak 1 dengan SYARAT kuota masih tersedia
    dan promo aktif. Mengembalikan True jika berhasil, False jika kuota penuh.

    Pengecekan kuota dilakukan DI DALAM perintah UPDATE (atomik), sehingga dua
    transaksi bersamaan tidak bisa memakai kuota terakhir dua kali.
    """
    kode = _rapikan_kode(kode)
    kursor = koneksi.execute(
        "UPDATE promo SET terpakai = terpakai + 1 "
        "WHERE kode = ? AND aktif = 1 "
        "AND (kuota IS NULL OR terpakai < kuota)", (kode,))
    return kursor.rowcount == 1
