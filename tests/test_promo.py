"""
tests/test_promo.py
===================
Pengujian modul promo.py: validasi promo, perhitungan diskon, CRUD, kuota.
"""

from tests.base import DBTestCase
import promo
from errors import PromoError


class TestPromo(DBTestCase):
    def test_seed_promo_dan_diskon_persen_nominal(self):
        hasil = promo.hitung_diskon("hemat10", 100000)  # huruf kecil -> dinormalisasi
        self.assertEqual(hasil["kode"], "HEMAT10")
        self.assertEqual(hasil["diskon"], 10000)
        hasil2 = promo.hitung_diskon("POTONGAN5000", 100000)
        self.assertEqual(hasil2["diskon"], 5000)

    def test_diskon_persen_dibulatkan_ke_bawah(self):
        promo.tambah_promo("PERSEN7", "persen", 7, 0, None, 1, None)
        self.assertEqual(promo.hitung_diskon("PERSEN7", 10001)["diskon"], 700)

    def test_diskon_nominal_tidak_melebihi_subtotal(self):
        promo.tambah_promo("BESAR", "nominal", 50000, 0, None, 1, None)
        self.assertEqual(promo.hitung_diskon("BESAR", 30000)["diskon"], 30000)

    def test_minimal_belanja_ditolak(self):
        with self.assertRaises(PromoError):
            promo.hitung_diskon("HEMAT10", 49000)

    def test_kode_tidak_ada_atau_kosong_ditolak(self):
        with self.assertRaises(PromoError):
            promo.hitung_diskon("TIDAKADA", 100000)
        with self.assertRaises(PromoError):
            promo.hitung_diskon("", 100000)

    def test_promo_kadaluarsa_dan_nonaktif_ditolak(self):
        promo.tambah_promo("LAMA", "persen", 10, 0, None, 1, "2020-01-01")
        with self.assertRaises(PromoError):
            promo.hitung_diskon("LAMA", 100000)
        promo.tambah_promo("Mati", "persen", 10, 0, None, 0, None)
        with self.assertRaises(PromoError):
            promo.hitung_diskon("MATI", 100000)

    def test_kuota_habis_ditolak(self):
        pid = promo.tambah_promo("KUOTA1", "persen", 5, 0, 1, 1, None)
        koneksi = self.db.get_connection()
        koneksi.execute("UPDATE promo SET terpakai=1 WHERE id=?", (pid,))
        koneksi.commit()
        koneksi.close()
        with self.assertRaises(PromoError):
            promo.hitung_diskon("KUOTA1", 100000)

    def test_crud_promo_dan_validasi(self):
        pid = promo.tambah_promo("baru10", "persen", 10, 20000, 5, 1, "2030-12-31")
        data = promo.get_promo_by_kode("BARU10")
        self.assertEqual(data["id"], pid)
        self.assertEqual(data["kode"], "BARU10")

        promo.update_promo(pid, "BARU20", "nominal", 20000, 30000, None, 0, None)
        data = promo.get_promo_by_kode("BARU20")
        self.assertEqual(data["nilai"], 20000)
        self.assertEqual(data["aktif"], 0)
        self.assertIsNone(promo.get_promo_by_kode("BARU10"))

        self.assertGreaterEqual(len(promo.get_all_promos()), 3)
        promo.hapus_promo(pid)
        self.assertIsNone(promo.get_promo_by_kode("BARU20"))

        with self.assertRaises(PromoError):
            promo.tambah_promo("HEMAT10", "persen", 5, 0, None, 1, None)  # kembar
        with self.assertRaises(PromoError):
            promo.tambah_promo("X", "persen", 5, 0, None, 1, None)  # kode pendek
        with self.assertRaises(PromoError):
            promo.tambah_promo("SALAH", "persen", 500, 0, None, 1, None)  # >100%
        with self.assertRaises(PromoError):
            promo.tambah_promo("TIPE", "gratis", 5, 0, None, 1, None)
        with self.assertRaises(PromoError):
            promo.tambah_promo("NOL", "nominal", 0, 0, None, 1, None)
        with self.assertRaises(PromoError):
            promo.tambah_promo("TANGGAL", "persen", 5, 0, None, 1, "31-12-2030")
        with self.assertRaises(PromoError):
            promo.update_promo(9999, "A", "persen", 5, 0, None, 1, None)
        with self.assertRaises(PromoError):
            promo.hapus_promo(9999)

    def test_pakai_promo_menambah_terpakai_dan_menghormati_kuota(self):
        promo.tambah_promo("SEKALI", "nominal", 1000, 0, 1, 1, None)
        koneksi = self.db.get_connection()
        try:
            self.assertTrue(promo.pakai_promo(koneksi, "sekali"))
            koneksi.commit()
            self.assertFalse(promo.pakai_promo(koneksi, "SEKALI"))  # kuota habis
            koneksi.rollback()
        finally:
            koneksi.close()
        self.assertEqual(promo.get_promo_by_kode("SEKALI")["terpakai"], 1)
