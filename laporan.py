"""
laporan.py
==========
MODUL LAPORAN & STATISTIK (khusus admin).

Semua fungsi di sini memakai QUERY AGREGASI SQL:
- COUNT(*)  : menghitung banyak baris
- SUM(...)  : menjumlahkan nilai kolom
- GROUP BY  : mengelompokkan data (per tanggal / per jadwal / per film)
- JOIN      : menggabungkan tabel pemesanan -> jadwal -> film/studio
- CASE WHEN : percabangan di dalam SQL (menghitung kursi berstatus dipesan)

Isi:
- ringkasan_pendapatan(dari, sampai) -> total transaksi, tiket, pendapatan,
                                        diskon, pajak (hanya status 'aktif')
- pendapatan_harian(dari, sampai)    -> rekap per tanggal transaksi
- okupansi_jadwal(dari, sampai)      -> tingkat keterisian kursi per jadwal
- film_terpopuler(limit)             -> film dengan tiket terjual terbanyak

Catatan filter tanggal:
- pendapatan memakai tanggal TRANSAKSI (pemesanan.tanggal_pesan)
- okupansi memakai tanggal TAYANG (jadwal.tanggal)

PIC: Shohib (promo & laporan)
"""

from database import get_connection


def _filter_tanggal(kolom, dari, sampai):
    """
    Menyusun potongan SQL "AND kolom >= ? AND kolom <= ?" secara aman
    (memakai parameter ?, bukan menyambung nilai ke string SQL).
    Mengembalikan (potongan_sql, daftar_parameter).
    """
    sql = ""
    parameter = []
    if dari is not None and str(dari).strip() != "":
        sql += f" AND {kolom} >= ?"
        parameter.append(str(dari).strip())
    if sampai is not None and str(sampai).strip() != "":
        sql += f" AND {kolom} <= ?"
        parameter.append(str(sampai).strip())
    return sql, parameter


def _limit_aman(limit, bawaan=5):
    """Memastikan LIMIT berupa bilangan bulat positif yang wajar."""
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        return bawaan
    if limit <= 0:
        return bawaan
    return min(limit, 100)


def ringkasan_pendapatan(dari=None, sampai=None):
    """
    Ringkasan keseluruhan transaksi AKTIF (yang dibatalkan tidak dihitung).
    Mengembalikan dict:
    {jumlah_transaksi, tiket_terjual, pendapatan, total_diskon, total_pajak}
    """
    sql = (
        "SELECT COUNT(*) AS jumlah_transaksi, "
        "       COALESCE(SUM(jumlah_tiket), 0) AS tiket_terjual, "
        "       COALESCE(SUM(total_bayar), 0) AS pendapatan, "
        "       COALESCE(SUM(diskon), 0) AS total_diskon, "
        "       COALESCE(SUM(pajak), 0) AS total_pajak "
        "FROM pemesanan WHERE status = 'aktif'")
    filter_sql, parameter = _filter_tanggal("date(tanggal_pesan)", dari, sampai)
    sql += filter_sql

    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchone()
    finally:
        koneksi.close()
    return dict(baris)


def pendapatan_harian(dari=None, sampai=None, limit=14):
    """Rekap pendapatan per tanggal transaksi (terbaru di atas)."""
    sql = (
        "SELECT date(tanggal_pesan) AS tanggal, "
        "       COUNT(*) AS jumlah_transaksi, "
        "       SUM(jumlah_tiket) AS tiket, "
        "       SUM(total_bayar) AS pendapatan "
        "FROM pemesanan WHERE status = 'aktif'")
    filter_sql, parameter = _filter_tanggal("date(tanggal_pesan)", dari, sampai)
    sql += filter_sql + " GROUP BY date(tanggal_pesan) ORDER BY tanggal DESC LIMIT ?"
    parameter.append(_limit_aman(limit, 14))

    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]


def okupansi_jadwal(dari=None, sampai=None):
    """
    Tingkat keterisian kursi tiap jadwal:
    persen = (kursi terjual / total kursi) x 100, dibulatkan 1 desimal.
    LEFT JOIN dipakai agar jadwal yang belum ada kursi terpesan tetap muncul.
    """
    sql = (
        "SELECT j.id AS jadwal_id, f.judul, j.tanggal, j.jam, s.nama AS studio, "
        "       COUNT(k.id) AS total_kursi, "
        "       COALESCE(SUM(CASE WHEN k.status = 'dipesan' THEN 1 ELSE 0 END), 0) "
        "           AS terjual "
        "FROM jadwal j "
        "JOIN film f   ON j.film_id = f.id "
        "JOIN studio s ON j.studio_id = s.id "
        "LEFT JOIN kursi k ON k.jadwal_id = j.id "
        "WHERE 1 = 1")
    filter_sql, parameter = _filter_tanggal("j.tanggal", dari, sampai)
    sql += filter_sql + " GROUP BY j.id ORDER BY j.tanggal, j.jam, j.id"

    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, parameter).fetchall()
    finally:
        koneksi.close()

    hasil = []
    for b in baris:
        data = dict(b)
        total = data["total_kursi"]
        data["persen"] = round(data["terjual"] * 100 / total, 1) if total else 0.0
        hasil.append(data)
    return hasil


def film_terpopuler(limit=5):
    """
    Film dengan penjualan tiket terbanyak (hanya dari transaksi aktif).
    Mengembalikan: film_id, judul, tiket_terjual, pendapatan_kotor.
    """
    sql = (
        "SELECT f.id AS film_id, f.judul, COUNT(d.id) AS tiket_terjual, "
        "       COALESCE(SUM(d.harga_satuan), 0) AS pendapatan_kotor "
        "FROM detail_pemesanan d "
        "JOIN pemesanan p ON d.pemesanan_id = p.id "
        "JOIN jadwal j    ON p.jadwal_id = j.id "
        "JOIN film f      ON j.film_id = f.id "
        "WHERE p.status = 'aktif' "
        "GROUP BY f.id, f.judul "
        "ORDER BY tiket_terjual DESC, f.judul ASC "
        "LIMIT ?")
    koneksi = get_connection()
    try:
        baris = koneksi.execute(sql, (_limit_aman(limit),)).fetchall()
    finally:
        koneksi.close()
    return [dict(b) for b in baris]
