"""
tests/test_gui_smoke.py
=======================
uji asap (smoke test) untuk seluruh halaman GUI.

Tujuan: memastikan setiap rute `show_...()` dapat menggambar halaman tanpa
error (import benar, nama fungsi service cocok, widget Tk valid). Jendela
Tk dibuat tersembunyi (withdraw) agar pengujian tidak mengganggu layar.

Jika Tk tidak tersedia (lingkungan tanpa layar), test ini dilewati (skip).

PIC: Aul (shell aplikasi, tampilan auth) & seluruh tim (halaman masing-masing)
"""

import tkinter as tk
import unittest

import auth
import tiket
from tests.base import DBTestCase


class GUISmokeTest(DBTestCase):

    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError as e:
            super().tearDown()
            self.skipTest(f"Tk tidak tersedia: {e}")
        self.root.withdraw()
        from app import BioskopApp
        self.app = BioskopApp(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        super().tearDown()

    def _login(self, username, password):
        self.app.user = auth.login(username, password)
        self.root.update_idletasks()

    def _render(self, panggil):
        panggil()
        self.root.update_idletasks()

    def test_halaman_auth_dan_logout(self):
        self._render(self.app.show_login)
        self._render(self.app.show_register)
        self._render(self.app.show_login)
        self.assertIsNone(self.app.user)

    def test_guard_tanpa_login_kembali_ke_login(self):
        self._render(lambda: self.app.show_dashboard())
        self._render(lambda: self.app.show_kelola_film())
        self._render(lambda: self.app.show_riwayat())
        self.assertIsNone(self.app.user)

    def test_guard_pelanggan_ditolak_halaman_admin(self):
        self._login("budi", "budi123")
        # pastikan_login(admin=True) menolak; dialog peringatan diganti sementara.
        import app as app_mod
        asli = app_mod.messagebox.showwarning
        app_mod.messagebox.showwarning = lambda *a, **k: None
        try:
            self._render(self.app.show_kelola_promo)
        finally:
            app_mod.messagebox.showwarning = asli

    def test_teks_struk_memuat_data_penting(self):
        from view_booking import teks_struk
        pesanan = self.pesan(1, ["A1"], promo="HEMAT10", uang=100000)
        teks = teks_struk(pesanan)
        for bagian in (pesanan["kode_booking"], "Avengers: Endgame", "A1",
                       "HEMAT10", "5,000", "4,500", "49,500"):
            self.assertIn(bagian, teks)

    def test_pelanggan_semua_halaman(self):
        self._login("budi", "budi123")

        self._render(lambda: self.app.show_dashboard())
        self._render(lambda: self.app.show_dashboard("Avengers", "Action"))
        self._render(lambda: self.app.show_dashboard("tidak-ada", "Semua"))
        self._render(lambda: self.app.show_jadwal(1))
        self._render(lambda: self.app.show_kursi(1))
        self._render(lambda: self.app.show_checkout(1, ["A1", "A2"]))

        pesanan = tiket.buat_pemesanan(
            2, 1, ["A3", "A4"], kode_promo=None,
            metode_bayar="Tunai", uang_bayar=500000)
        self._render(lambda: self.app.show_struk(pesanan))
        self._render(self.app.show_riwayat)

        # Pendaftaran pelanggan baru lewat service lalu tampilkan lagi.
        auth.register("Pelanggan Baru", "baru", "rahasia123")
        self._render(self.app.show_login)

    def test_admin_semua_halaman(self):
        self._login("admin", "admin123")

        self._render(lambda: self.app.show_dashboard())
        self._render(self.app.show_kelola_film)
        self._render(self.app.show_kelola_studio)
        self._render(self.app.show_kelola_jadwal)
        self._render(self.app.show_kelola_promo)
        self._render(self.app.show_laporan)
        self._render(lambda: self.app.show_laporan("2020-01-01", "2099-12-31"))

        pesanan = tiket.buat_pemesanan(
            2, 1, ["A1"], kode_promo="HEMAT10",
            metode_bayar="QRIS")
        self._render(lambda: self.app.show_struk(pesanan))
        self._render(self.app.show_riwayat)
        self._render(self.app.show_laporan)


if __name__ == "__main__":
    unittest.main()
