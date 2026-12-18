"""
tests/test_laporan.py
=====================
Pengujian laporan.py (query agregasi SQL): ringkasan pendapatan, pendapatan
harian, okupansi jadwal, dan film terpopuler. Transaksi 'dibatalkan' tidak
boleh ikut dihitung sebagai pendapatan.
"""

from datetime import date, timedelta
from tests.base import DBTestCase
import laporan


class TestLaporan(DBTestCase):
    def setUp(self):
        super().setUp()
        self.j = self.jadwal_pertama()           # harga 40.000, Studio 1 (36 kursi)
        self.hari_ini = date.today().strftime("%Y-%m-%d")

    def test_ringkasan_hanya_menghitung_transaksi_aktif(self):
        # Dua transaksi aktif: 1 tiket (total 44.000) + 2 tiket promo HEMAT10
        # (subtotal 80.000, diskon 8.000, pajak 7.200, total 79.200).
        self.pesan(self.j["id"], ["A1"], uang=100000)
        p_batal = self.pesan(self.j["id"], ["A2"], uang=100000)
        self.pesan(self.j["id"], ["A3", "A4"], promo="HEMAT10", uang=100000)
        import riwayat
        riwayat.batalkan_pemesanan(p_batal["id"], user_id=self.pelanggan_id())

        r = laporan.ringkasan_pendapatan()
        self.assertEqual(r["jumlah_transaksi"], 2)
        self.assertEqual(r["tiket_terjual"], 3)
        self.assertEqual(r["pendapatan"], 44000 + 79200)
        self.assertEqual(r["total_diskon"], 8000)
        self.assertEqual(r["total_pajak"], 4000 + 7200)

    def test_ringkasan_dengan_filter_tanggal(self):
        self.pesan(self.j["id"], ["A1"], uang=100000)
        self.assertEqual(laporan.ringkasan_pendapatan(self.hari_ini, self.hari_ini)
                         ["pendapatan"], 44000)
        self.assertEqual(laporan.ringkasan_pendapatan("2099-01-01", "2099-12-31")
                         ["jumlah_transaksi"], 0)

    def test_pendapatan_harian(self):
        self.pesan(self.j["id"], ["A1"], uang=100000)
        self.pesan(self.j["id"], ["A2"], uang=100000)
        baris = laporan.pendapatan_harian()
        self.assertEqual(len(baris), 1)
        self.assertEqual(baris[0]["tanggal"], self.hari_ini)
        self.assertEqual(baris[0]["jumlah_transaksi"], 2)
        self.assertEqual(baris[0]["tiket"], 2)
        self.assertEqual(baris[0]["pendapatan"], 88000)
        self.assertEqual(laporan.pendapatan_harian("2099-01-01", "2099-12-31"), [])

    def test_okupansi_jadwal(self):
        self.pesan(self.j["id"], ["A1", "A2"], uang=100000)
        baris = [b for b in laporan.okupansi_jadwal() if b["jadwal_id"] == self.j["id"]][0]
        self.assertEqual(baris["total_kursi"], 36)
        self.assertEqual(baris["terjual"], 2)
        self.assertEqual(baris["persen"], round(2 / 36 * 100, 1))
        # Filter tanggal tayang: hari ini ada, tahun 2099 kosong.
        self.assertTrue(laporan.okupansi_jadwal(self.hari_ini, self.hari_ini))
        self.assertEqual(laporan.okupansi_jadwal("2099-01-01", "2099-12-31"), [])

    def test_okupansi_setelah_pembatalan_kembali_nol(self):
        p = self.pesan(self.j["id"], ["A1"], uang=100000)
        import riwayat
        riwayat.batalkan_pemesanan(p["id"], user_id=self.pelanggan_id())
        baris = [b for b in laporan.okupansi_jadwal() if b["jadwal_id"] == self.j["id"]][0]
        self.assertEqual(baris["terjual"], 0)
        self.assertEqual(baris["persen"], 0.0)

    def test_film_terpopuler_berdasarkan_tiket_aktif(self):
        # Frozen II (jadwal pertama) 3 tiket; film lain 1 tiket.
        self.pesan(self.j["id"], ["A1", "A2", "A3"], uang=200000)
        jadwal_lain = [b for b in self._semua_jadwal()
                       if b["film_id"] != self.j["film_id"]][0]
        self.pesan(jadwal_lain["id"], ["A1"], uang=200000)
        baris = laporan.film_terpopuler()
        self.assertEqual(baris[0]["judul"], self.j["judul"])
        self.assertEqual(baris[0]["tiket_terjual"], 3)
        self.assertEqual(baris[0]["pendapatan_kotor"], 3 * self.j["harga"])
        self.assertEqual(len(laporan.film_terpopuler(limit=1)), 1)

    def _semua_jadwal(self):
        import jadwal
        return jadwal.get_all_jadwal()
