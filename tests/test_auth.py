"""
tests/test_auth.py
==================
Pengujian modul auth.py (registrasi, login, penyimpanan password aman).
"""

from tests.base import DBTestCase
import auth
from errors import AuthError


class TestAuth(DBTestCase):
    def test_seed_admin_dan_lima_pelanggan_bisa_login(self):
        admin = auth.login("admin", "admin123")
        self.assertEqual(admin["role"], "admin")
        for username, sandi in [
            ("Aul", "aul123"),
            ("Shohib", "shohib123"),
            ("Ilham", "ilham123"),
            ("Fadil", "fadil123"),
            ("Raka", "raka123"),
        ]:
            akun = auth.login(username, sandi)
            self.assertEqual(akun["role"], "pelanggan")
            self.assertEqual(akun["username"], username.lower())
            self.assertEqual(akun["nama"], username)
        koneksi = self.db.get_connection()
        try:
            usernames = {baris["username"] for baris in
                         koneksi.execute("SELECT username FROM users")}
        finally:
            koneksi.close()
        self.assertEqual(usernames, {
            "admin", "aul", "shohib", "ilham", "fadil", "raka"})

    def test_register_lalu_login_berhasil(self):
        user = auth.register("Siti Aminah", "siti", "rahasia123")
        self.assertEqual(user["role"], "pelanggan")
        masuk = auth.login("siti", "rahasia123")
        self.assertEqual(masuk["id"], user["id"])
        self.assertEqual(masuk["nama"], "Siti Aminah")

    def test_username_duplikat_ditolak(self):
        with self.assertRaises(AuthError):
            auth.register("Aul Lain", "AUL", "password123")

    def test_password_salah_ditolak(self):
        with self.assertRaises(AuthError):
            auth.login("aul", "salah")

    def test_username_tidak_ada_ditolak(self):
        with self.assertRaises(AuthError):
            auth.login("tidakada", "apapun")

    def test_password_tidak_disimpan_plaintext(self):
        auth.register("Rina", "rina", "sandiRahasia1")
        koneksi = self.db.get_connection()
        baris = koneksi.execute(
            "SELECT password_hash, salt FROM users WHERE username='rina'"
        ).fetchone()
        koneksi.close()
        self.assertNotEqual(baris["password_hash"], "sandiRahasia1")
        self.assertTrue(len(baris["password_hash"]) >= 32)
        self.assertTrue(len(baris["salt"]) >= 16)

    def test_validasi_registrasi(self):
        with self.assertRaises(AuthError):
            auth.register("", "userbaru", "password123")       # nama kosong
        with self.assertRaises(AuthError):
            auth.register("Nama", "ab", "password123")          # username pendek
        with self.assertRaises(AuthError):
            auth.register("Nama", "nama ok", "password123")     # ada spasi
        with self.assertRaises(AuthError):
            auth.register("Nama", "userbaru", "123")            # password pendek

    def test_hash_password_acak_karena_salt_berbeda(self):
        h1, s1 = auth.hash_password("samasandi")
        h2, s2 = auth.hash_password("samasandi")
        self.assertNotEqual(s1, s2)
        self.assertNotEqual(h1, h2)
        self.assertTrue(auth.verifikasi_password("samasandi", h1, s1))
        self.assertFalse(auth.verifikasi_password("salah", h1, s1))
