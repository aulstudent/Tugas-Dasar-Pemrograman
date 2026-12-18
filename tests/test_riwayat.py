"""
tests/test_riwayat.py
=====================
Pengujian riwayat.py: riwayat per user/semua, cari kode booking, dan
pembatalan (status berubah, kursi kembali tersedia, kuota promo kembali).
"""

from tests.base import DBTestCase
import riwayat
import promo
from errors import BookingError


class TestRiwayat(DBTestCase):
    def test_riwayat_user_hanya_menampilkan_miliknya(self):
        j = self.jadwal_pertama()
        p_budi = self.pesan(j["id"], ["A1"])
        p_admin = self.pesan(j["id"], ["A2"], user_id=self.admin_id())

        milik_budi = riwayat.riwayat_user(self.pelanggan_id())
        self.assertEqual(len(milik_budi), 1)
        self.assertEqual(milik_budi[0]["kode_booking"], p_budi["kode_booking"])
        self.assertEqual(milik_budi[0]["judul"], j["judul"])
        self.assertEqual(milik_budi[0]["studio"], j["studio"])
        self.assertEqual(milik_budi[0]["kursi"], "A1")
        self.assertEqual(milik_budi[0]["status"], "aktif")

        semua = riwayat.riwayat_semua()
        self.assertEqual(len(semua), 2)
        self.assertEqual({b["kode_booking"] for b in semua},
                         {p_budi["kode_booking"], p_admin["kode_booking"]})
        self.assertIn("nama_user", semua[0])

    def test_cari_kode_booking(self):
        j = self.jadwal_pertama()
        p = self.pesan(j["id"], ["B1", "B2"])
        ketemu = riwayat.cari_kode_booking(p["kode_booking"].lower())
        self.assertIsNotNone(ketemu)
        self.assertEqual(ketemu["id"], p["id"])
        self.assertEqual(ketemu["kursi"], ["B1", "B2"])
        self.assertIsNone(riwayat.cari_kode_booking(p["kode_booking"],
                                                    user_id=self.admin_id()))
        self.assertIsNotNone(riwayat.cari_kode_booking(p["kode_booking"],
                                                       user_id=self.pelanggan_id()))
        self.assertIsNone(riwayat.cari_kode_booking("XXI-00000000-000000"))

    def test_batal_mengembalikan_kursi_dan_kuota_promo(self):
        j = self.jadwal_pertama()                # 40.000 / tiket
        p = self.pesan(j["id"], ["A1", "A2"], promo="HEMAT10", uang=100000)
        self.assertEqual(promo.get_promo_by_kode("HEMAT10")["terpakai"], 1)

        hasil = riwayat.batalkan_pemesanan(p["id"], user_id=self.pelanggan_id())
        self.assertEqual(hasil["status"], "dibatalkan")
        self.assertEqual(hasil["refund"], p["total_bayar"])
        self.assertEqual(hasil["kursi"], ["A1", "A2"])

        data = riwayat.riwayat_user(self.pelanggan_id())[0]
        self.assertEqual(data["status"], "dibatalkan")
        self.assertIsNotNone(data["waktu_batal"])
        self.assertEqual(promo.get_promo_by_kode("HEMAT10")["terpakai"], 0)

        koneksi = self.db.get_connection()
        try:
            status_kursi = [b["status"] for b in koneksi.execute(
                "SELECT status FROM kursi WHERE jadwal_id=? AND nomor_kursi IN ('A1','A2')",
                (j["id"],))]
        finally:
            koneksi.close()
        self.assertEqual(status_kursi, ["tersedia", "tersedia"])

        # Kursi & promo bisa dipakai lagi setelah dibatalkan.
        p2 = self.pesan(j["id"], ["A1", "A2"], promo="HEMAT10", uang=100000)
        self.assertEqual(p2["diskon"], 8000)
        self.assertEqual(promo.get_promo_by_kode("HEMAT10")["terpakai"], 1)

    def test_orang_lain_tidak_boleh_membatalkan(self):
        j = self.jadwal_pertama()
        p = self.pesan(j["id"], ["C1"])
        with self.assertRaises(BookingError):
            riwayat.batalkan_pemesanan(p["id"], user_id=self.admin_id(), admin=False)
        self.assertEqual(riwayat.riwayat_user(self.pelanggan_id())[0]["status"], "aktif")

    def test_admin_boleh_membatalkan_dan_tidak_bisa_dua_kali(self):
        j = self.jadwal_pertama()
        p = self.pesan(j["id"], ["C2"])
        hasil = riwayat.batalkan_pemesanan(p["id"], user_id=self.admin_id(), admin=True)
        self.assertEqual(hasil["status"], "dibatalkan")
        with self.assertRaises(BookingError):
            riwayat.batalkan_pemesanan(p["id"], user_id=self.admin_id(), admin=True)

    def test_pemesanan_tidak_ditemukan(self):
        with self.assertRaises(BookingError):
            riwayat.batalkan_pemesanan(99999, user_id=self.pelanggan_id())
