"""
tests/test_tiket.py
===================
Pengujian mesin pemesanan (tiket.py): perhitungan pajak/diskon, booking
atomik, pencegahan double-booking, validasi pembayaran, dan kode booking.
"""

import re
from tests.base import DBTestCase
import tiket
from errors import BookingError, PromoError


class TestPerhitungan(DBTestCase):
    def test_hitung_ringkasan_tanpa_promo(self):
        r = tiket.hitung_ringkasan(50000, 2)
        self.assertEqual(r["subtotal"], 100000)
        self.assertEqual(r["diskon"], 0)
        self.assertEqual(r["pajak"], 10000)     # PPN 10% dari 100.000
        self.assertEqual(r["total"], 110000)
        self.assertIsNone(r["promo"])

    def test_hitung_ringkasan_dengan_promo_persen_dan_nominal(self):
        r = tiket.hitung_ringkasan(50000, 2, "hemat10")
        self.assertEqual(r["diskon"], 10000)
        self.assertEqual(r["pajak"], 9000)      # 10% x (100.000 - 10.000)
        self.assertEqual(r["total"], 99000)
        self.assertEqual(r["promo"]["kode"], "HEMAT10")

        r2 = tiket.hitung_ringkasan(50000, 2, "POTONGAN5000")
        self.assertEqual(r2["subtotal"], 100000)
        self.assertEqual(r2["diskon"], 5000)
        self.assertEqual(r2["pajak"], 9500)
        self.assertEqual(r2["total"], 104500)


class TestBooking(DBTestCase):
    def test_buat_pemesanan_tunai_berhasil_dan_kursi_terkunci(self):
        j = self.jadwal_pertama()                 # Frozen II, 40.000
        hasil = self.pesan(j["id"], ["A1"], uang=100000)

        self.assertRegex(hasil["kode_booking"], r"^XXI-\d{8}-[0-9A-F]{6}$")
        self.assertEqual(hasil["subtotal"], 40000)
        self.assertEqual(hasil["diskon"], 0)
        self.assertEqual(hasil["pajak"], 4000)
        self.assertEqual(hasil["total_bayar"], 44000)
        self.assertEqual(hasil["kembalian"], 56000)
        self.assertEqual(hasil["status"], "aktif")
        self.assertEqual(hasil["judul"], j["judul"])
        self.assertEqual(hasil["studio"], j["studio"])
        self.assertEqual(hasil["daftar_kursi"], ["A1"])

        kursi = {k["nomor_kursi"]: k["status"] for k in tiket.get_kursi(j["id"])}
        self.assertEqual(len(kursi), 36)
        self.assertEqual(kursi["A1"], "dipesan")
        self.assertEqual(kursi["A2"], "tersedia")

        koneksi = self.db.get_connection()
        try:
            p = koneksi.execute("SELECT * FROM pemesanan").fetchall()
            d = koneksi.execute("SELECT * FROM detail_pemesanan").fetchall()
        finally:
            koneksi.close()
        self.assertEqual(len(p), 1)
        self.assertEqual(len(d), 1)
        self.assertEqual(d[0]["harga_satuan"], 40000)

    def test_buat_pemesanan_non_tunai_otomatis_pas(self):
        j = self.jadwal_pertama()
        hasil = self.pesan(j["id"], ["A2"], metode="QRIS", uang=None)
        self.assertEqual(hasil["metode_bayar"], "QRIS")
        self.assertEqual(hasil["uang_bayar"], hasil["total_bayar"])
        self.assertEqual(hasil["kembalian"], 0)

    def test_uang_kurang_ditolak_dan_tidak_menyimpan_apa_pun(self):
        j = self.jadwal_pertama()
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["B1"], uang=1000)
        self._pastikan_tidak_ada_pemesanan_baru(j["id"], "B1", jumlah_awal=0)

    def test_double_booking_ditolak_dan_rollback_kursi_lain(self):
        j = self.jadwal_pertama()
        self.pesan(j["id"], ["A1"])
        self.pesan(j["id"], ["A3"])
        # A2 masih tersedia, tapi A1 sudah dipesan -> seluruh transaksi gagal.
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["A2", "A1"])

        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
            status_a2 = koneksi.execute(
                "SELECT status FROM kursi WHERE jadwal_id=? AND nomor_kursi='A2'",
                (j["id"],)).fetchone()["status"]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, 2)       # tidak bertambah
        self.assertEqual(status_a2, "tersedia")

    def test_kursi_yang_sama_tidak_bisa_dipesan_dua_kali(self):
        j = self.jadwal_pertama()
        self.pesan(j["id"], ["C3"])
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["C3"])
        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, 1)

    def test_input_tidak_valid_ditolak(self):
        j = self.jadwal_pertama()
        with self.assertRaises(BookingError):
            self.pesan(j["id"], [])
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["A1", "A1"])       # duplikat
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["Z9"])            # kursi tidak ada
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["A1"], metode="Bitcoin")
        with self.assertRaises(BookingError):
            self.pesan(99999, ["A1"])
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["A1"], uang=None)  # Tunai tanpa nominal
        with self.assertRaises(BookingError):
            self.pesan(j["id"], ["A1"], uang="abc")
        with self.assertRaises(BookingError):
            tiket.buat_pemesanan(99999, j["id"], ["A1"], metode_bayar="QRIS")
        # pastikan tidak ada yang tersimpan & kursi tetap tersedia
        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
            status = koneksi.execute(
                "SELECT status FROM kursi WHERE jadwal_id=? AND nomor_kursi='A1'",
                (j["id"],)).fetchone()["status"]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, 0)
        self.assertEqual(status, "tersedia")

    def test_promo_diterapkan_dan_kuota_bertambah(self):
        j = self.jadwal_pertama()                 # harga 40.000
        hasil = self.pesan(j["id"], ["A1", "A2"], promo="hemat10", uang=100000)
        self.assertEqual(hasil["subtotal"], 80000)
        self.assertEqual(hasil["diskon"], 8000)
        self.assertEqual(hasil["pajak"], 7200)
        self.assertEqual(hasil["total_bayar"], 79200)
        self.assertEqual(hasil["kembalian"], 20800)
        self.assertEqual(hasil["kode_promo"], "HEMAT10")

        import promo
        self.assertEqual(promo.get_promo_by_kode("HEMAT10")["terpakai"], 1)

    def test_promo_tidak_memenuhi_syarat_tidak_mengubah_kuota(self):
        j = self.jadwal_pertama()
        with self.assertRaises(PromoError):        # 1 tiket 40.000 < minimal 50.000
            self.pesan(j["id"], ["A1"], promo="HEMAT10")
        import promo
        self.assertEqual(promo.get_promo_by_kode("HEMAT10")["terpakai"], 0)
        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, 0)

    def test_kuota_promo_habis_saat_booking_ditolak(self):
        import promo
        promo.tambah_promo("SEKALI", "nominal", 1000, 0, 1, 1, None)
        j = self.jadwal_pertama()
        self.pesan(j["id"], ["A1"], promo="SEKALI", uang=100000)
        with self.assertRaises(PromoError):
            self.pesan(j["id"], ["A2"], promo="SEKALI", uang=100000)
        self.assertEqual(promo.get_promo_by_kode("SEKALI")["terpakai"], 1)
        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
            status = koneksi.execute(
                "SELECT status FROM kursi WHERE jadwal_id=? AND nomor_kursi='A2'",
                (j["id"],)).fetchone()["status"]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, 1)
        self.assertEqual(status, "tersedia")

    def test_kode_booking_unik_antar_transaksi(self):
        j = self.jadwal_pertama()
        a = self.pesan(j["id"], ["A1"])
        b = self.pesan(j["id"], ["A2"])
        c = self.pesan(j["id"], ["A3"], metode="Debit", uang=None)
        self.assertEqual(len({a["kode_booking"], b["kode_booking"],
                              c["kode_booking"]}), 3)

    # ---- helper ----
    def _pastikan_tidak_ada_pemesanan_baru(self, jadwal_id, nomor, jumlah_awal):
        koneksi = self.db.get_connection()
        try:
            jumlah = koneksi.execute("SELECT COUNT(*) FROM pemesanan").fetchone()[0]
            detail = koneksi.execute(
                "SELECT COUNT(*) FROM detail_pemesanan").fetchone()[0]
            status = koneksi.execute(
                "SELECT status FROM kursi WHERE jadwal_id=? AND nomor_kursi=?",
                (jadwal_id, nomor)).fetchone()["status"]
        finally:
            koneksi.close()
        self.assertEqual(jumlah, jumlah_awal)
        self.assertEqual(detail, jumlah_awal)
        self.assertEqual(status, "tersedia")
