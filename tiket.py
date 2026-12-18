"""
tiket.py
========
MODUL INTI PEMESANAN TIKET (booking engine).

Isi:
- get_kursi(jadwal_id)                       -> daftar kursi + status
- hitung_ringkasan(harga, jumlah, promo)     -> subtotal, diskon, pajak, total
- buat_pemesanan(user_id, jadwal_id, kursi, kode_promo, metode, uang_bayar)
- get_pemesanan_by_id(pemesanan_id)          -> data lengkap untuk struk

=== ALUR buat_pemesanan() (ATOMIK / SEMUA ATAU TIDAK SAMA SEKALI) ===
1. BEGIN IMMEDIATE   -> kunci database untuk menulis; transaksi dimulai.
2. Ambil jadwal (harga, film, studio) dan pastikan user ada.
3. Cek ulang SEMUA kursi yang diminta masih berstatus 'tersedia'.
4. Hitung subtotal, diskon promo, PPN 10%, total.
5. Validasi pembayaran:
   - Tunai : uang_bayar wajib ada dan >= total; kembalian = uang - total.
   - QRIS/Debit : dianggap bayar pas; uang_bayar = total; kembalian = 0.
6. Naikkan kuota promo terpakai (hanya jika masih tersedia).
7. INSERT pemesanan + detail_pemesanan, lalu UPDATE status kursi menjadi
   'dipesan' (dengan syarat status masih 'tersedia').
8. COMMIT. Jika ada error di langkah mana pun -> ROLLBACK (tidak ada data
   setengah jadi, kursi tidak terkunci, kuota promo tidak berkurang).

Kenapa dicek ulang di langkah 3 & 7?
Karena antara user memilih kursi di layar dan menekan "Konfirmasi", kursi
bisa saja sudah dipesan transaksi lain. Cek di database (bukan hanya di GUI)
adalah pengaman terakhir untuk mencegah DOUBLE BOOKING.

PIC: Ilham (mesin pemesanan / booking engine)
"""

import secrets
import sqlite3
from datetime import datetime

import promo
from database import get_connection
from errors import AppError, BookingError

PAJAK_PERSEN = 10                         # PPN 10%
METODE_BAYAR = ("Tunai", "QRIS", "Debit")


def get_kursi(jadwal_id):
    """Daftar kursi milik sebuah jadwal: [{nomor_kursi, status}, ...]."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT nomor_kursi, status FROM kursi WHERE jadwal_id = ? "
            "ORDER BY id", (jadwal_id,)).fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def hitung_ringkasan(harga_satuan, jumlah_tiket, kode_promo=None):
    """
    Menghitung rincian biaya (fungsi murni perhitungan + cek promo).

    Rumus:
        subtotal = harga_satuan x jumlah_tiket
        diskon   = diskon promo (0 jika tanpa promo)
        pajak    = 10% x (subtotal - diskon)   <- PPN dihitung setelah diskon
        total    = subtotal - diskon + pajak

    Mengembalikan dict:
    {harga_satuan, jumlah_tiket, subtotal, diskon, pajak, total, promo}
    (promo = dict rincian dari promo.hitung_diskon, atau None)
    """
    try:
        harga_satuan = int(harga_satuan)
        jumlah_tiket = int(jumlah_tiket)
    except (TypeError, ValueError):
        raise BookingError("Harga dan jumlah tiket harus berupa angka.")
    if harga_satuan <= 0 or jumlah_tiket <= 0:
        raise BookingError("Harga dan jumlah tiket harus lebih dari 0.")

    subtotal = harga_satuan * jumlah_tiket
    rincian_promo = None
    diskon = 0

    if kode_promo is not None and str(kode_promo).strip() != "":
        # promo.hitung_diskon () melempar PromoError jika kode tidak valid.
        rincian_promo = promo.hitung_diskon(kode_promo, subtotal)
        diskon = rincian_promo["diskon"]

    dasar_pengenaan = subtotal - diskon
    # // = pembagian bulat (rupiah selalu bilangan bulat).
    pajak = (dasar_pengenaan * PAJAK_PERSEN) // 100
    total = dasar_pengenaan + pajak

    return {
        "harga_satuan": harga_satuan,
        "jumlah_tiket": jumlah_tiket,
        "subtotal": subtotal,
        "diskon": diskon,
        "pajak": pajak,
        "total": total,
        "promo": rincian_promo,
    }


def _buat_kode_booking(koneksi):
    """
    Membuat kode booking unik berformat XXI-YYYYMMDD-XXXXXX.
    Contoh: XXI-20261218-9F3A1C. XXXXXX = 6 digit heksadesimal acak (secrets).
    Dicek ke database agar tidak bentrok dengan kode yang sudah ada.
    """
    tanggal = datetime.now().strftime("%Y%m%d")
    for _ in range(10):
        kode = f"XXI-{tanggal}-{secrets.token_hex(3).upper()}"
        ada = koneksi.execute(
            "SELECT 1 FROM pemesanan WHERE kode_booking = ?", (kode,)).fetchone()
        if ada is None:
            return kode
    raise BookingError("Gagal membuat kode booking unik. Silakan coba lagi.")


def _validasi_daftar_kursi(daftar_kursi):
    """Memastikan daftar kursi berupa list string unik yang tidak kosong."""
    if not isinstance(daftar_kursi, (list, tuple)) or len(daftar_kursi) == 0:
        raise BookingError("Pilih minimal satu kursi.")
    hasil = []
    for k in daftar_kursi:
        if not isinstance(k, str) or not k.strip():
            raise BookingError("Nomor kursi tidak valid.")
        hasil.append(k.strip().upper())
    if len(set(hasil)) != len(hasil):
        raise BookingError("Kursi yang sama tidak boleh dipilih dua kali.")
    return hasil


def buat_pemesanan(user_id, jadwal_id, daftar_kursi, kode_promo=None,
                   metode_bayar="Tunai", uang_bayar=None):
    """
    Menyimpan satu transaksi pemesanan secara ATOMIK.

    Parameter:
    - user_id     : id pelanggan yang memesan
    - jadwal_id   : jadwal tayang yang dipilih
    - daftar_kursi: list nomor kursi, contoh ['A1', 'A2']
    - kode_promo  : kode promo (opsional, None = tanpa promo)
    - metode_bayar: 'Tunai' | 'QRIS' | 'Debit'
    - uang_bayar  : nominal uang (wajib untuk Tunai; diabaikan untuk non-tunai)

    Mengembalikan dict lengkap pesanan (dipakai untuk halaman struk).
    Melempar BookingError / PromoError bila gagal (database tidak berubah).
    """
    daftar_kursi = _validasi_daftar_kursi(daftar_kursi)
    metode_bayar = (metode_bayar or "").strip()
    if metode_bayar not in METODE_BAYAR:
        raise BookingError("Metode pembayaran tidak dikenal.")
    kode_promo = (str(kode_promo).strip().upper()
                  if kode_promo is not None and str(kode_promo).strip() else None)

    koneksi = get_connection()
    try:
        # ---------- LANGKAH 1: mulai transaksi (kunci tulis) ----------
        koneksi.execute("BEGIN IMMEDIATE")

        # ---------- LANGKAH 2: data jadwal, film, studio, user ----------
        jadwal = koneksi.execute(
            "SELECT j.id, j.film_id, j.studio_id, j.tanggal, j.jam, j.harga, "
            "       f.judul, f.genre, s.nama AS studio "
            "FROM jadwal j "
            "JOIN film f ON j.film_id = f.id "
            "JOIN studio s ON j.studio_id = s.id "
            "WHERE j.id = ?", (jadwal_id,)).fetchone()
        if jadwal is None:
            raise BookingError("Jadwal tidak ditemukan.")
        if koneksi.execute("SELECT id FROM users WHERE id = ?",
                           (user_id,)).fetchone() is None:
            raise BookingError("Pengguna tidak ditemukan.")

        # ---------- LANGKAH 3: cek ulang ketersediaan SEMUA kursi ----------
        tanda = ",".join("?" * len(daftar_kursi))
        baris_kursi = koneksi.execute(
            f"SELECT nomor_kursi, status FROM kursi "
            f"WHERE jadwal_id = ? AND nomor_kursi IN ({tanda})",
            [jadwal_id, *daftar_kursi]).fetchall()
        peta_status = {b["nomor_kursi"]: b["status"] for b in baris_kursi}

        tidak_ada = [k for k in daftar_kursi if k not in peta_status]
        if tidak_ada:
            raise BookingError(
                "Kursi tidak ditemukan pada jadwal ini: " + ", ".join(tidak_ada))
        sudah_dipesan = [k for k in daftar_kursi
                         if peta_status[k] != "tersedia"]
        if sudah_dipesan:
            raise BookingError(
                "Kursi sudah dipesan: " + ", ".join(sudah_dipesan))

        # ---------- LANGKAH 4: hitung subtotal, diskon, pajak, total ----------
        harga_satuan = jadwal["harga"]
        ringkasan = hitung_ringkasan(harga_satuan, len(daftar_kursi), kode_promo)

        # ---------- LANGKAH 5: validasi pembayaran ----------
        if metode_bayar == "Tunai":
            if uang_bayar is None or str(uang_bayar).strip() == "":
                raise BookingError("Nominal uang pembayaran wajib diisi.")
            try:
                uang = int(str(uang_bayar).strip())
            except ValueError:
                raise BookingError("Nominal uang harus berupa angka.")
            if uang < ringkasan["total"]:
                raise BookingError(
                    f"Uang pembayaran kurang. Total tagihan Rp {ringkasan['total']:,}.")
            kembalian = uang - ringkasan["total"]
        else:
            # QRIS / Debit disimulasikan selalu bayar pas.
            uang = ringkasan["total"]
            kembalian = 0

        # ---------- LANGKAH 6: pakai kuota promo (jika ada) ----------
        kode_promo_final = None
        if ringkasan["promo"] is not None:
            kode_promo_final = ringkasan["promo"]["kode"]
            if not promo.pakai_promo(koneksi, kode_promo_final):
                raise BookingError(
                    "Kode promo tidak berlaku lagi atau kuota promo sudah habis.")

        # ---------- LANGKAH 7: simpan pemesanan + detail + kunci kursi ----------
        kode_booking = _buat_kode_booking(koneksi)
        waktu_pesan = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        kursor = koneksi.execute(
            "INSERT INTO pemesanan (kode_booking, user_id, jadwal_id, tanggal_pesan, "
            "jumlah_tiket, subtotal, kode_promo, diskon, pajak, total_bayar, "
            "uang_bayar, kembalian, metode_bayar, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'aktif')",
            (kode_booking, user_id, jadwal_id, waktu_pesan, len(daftar_kursi),
             ringkasan["subtotal"], kode_promo_final, ringkasan["diskon"],
             ringkasan["pajak"], ringkasan["total"], uang, kembalian, metode_bayar))
        pemesanan_id = kursor.lastrowid

        for nomor in daftar_kursi:
            koneksi.execute(
                "INSERT INTO detail_pemesanan (pemesanan_id, nomor_kursi, harga_satuan) "
                "VALUES (?, ?, ?)", (pemesanan_id, nomor, harga_satuan))
            # Update hanya jika status MASIH tersedia; rowcount harus 1.
            ubah = koneksi.execute(
                "UPDATE kursi SET status = 'dipesan' "
                "WHERE jadwal_id = ? AND nomor_kursi = ? AND status = 'tersedia'",
                (jadwal_id, nomor))
            if ubah.rowcount != 1:
                raise BookingError(f"Kursi {nomor} gagal dikunci (sudah dipesan).")

        # ---------- LANGKAH 8: commit ----------
        koneksi.commit()

        return {
            "id": pemesanan_id,
            "kode_booking": kode_booking,
            "user_id": user_id,
            "jadwal_id": jadwal_id,
            "film_id": jadwal["film_id"],
            "judul": jadwal["judul"],
            "genre": jadwal["genre"],
            "studio": jadwal["studio"],
            "tanggal": jadwal["tanggal"],
            "jam": jadwal["jam"],
            "harga_satuan": harga_satuan,
            "daftar_kursi": daftar_kursi,
            "jumlah_tiket": len(daftar_kursi),
            "subtotal": ringkasan["subtotal"],
            "kode_promo": kode_promo_final,
            "diskon": ringkasan["diskon"],
            "pajak": ringkasan["pajak"],
            "total_bayar": ringkasan["total"],
            "uang_bayar": uang,
            "kembalian": kembalian,
            "metode_bayar": metode_bayar,
            "status": "aktif",
            "tanggal_pesan": waktu_pesan,
        }

    except AppError:
        # Error aturan bisnis (validasi/promo/booking) -> batalkan semua perubahan.
        koneksi.rollback()
        raise
    except sqlite3.Error as e:
        koneksi.rollback()
        raise BookingError(f"Gagal menyimpan pemesanan: {e}") from e
    except Exception:
        koneksi.rollback()
        raise
    finally:
        koneksi.close()


def get_pemesanan_by_id(pemesanan_id):
    """Mengambil satu pemesanan + info film/jadwal/studio (atau None)."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT p.*, j.tanggal, j.jam, j.harga AS harga_satuan, j.film_id, "
            "       f.judul, f.genre, s.nama AS studio, u.nama AS nama_user "
            "FROM pemesanan p "
            "JOIN jadwal j ON p.jadwal_id = j.id "
            "JOIN film f ON j.film_id = f.id "
            "JOIN studio s ON j.studio_id = s.id "
            "JOIN users u ON p.user_id = u.id "
            "WHERE p.id = ?", (pemesanan_id,)).fetchone()
        if baris is None:
            return None
        data = dict(baris)
        data["daftar_kursi"] = [
            b["nomor_kursi"] for b in koneksi.execute(
                "SELECT nomor_kursi FROM detail_pemesanan "
                "WHERE pemesanan_id = ? ORDER BY id", (pemesanan_id,)).fetchall()]
        return data
    finally:
        koneksi.close()
