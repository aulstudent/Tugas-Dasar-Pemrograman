"""
tests/base.py
=============
Kelas dasar untuk semua test.

Setiap test memakai database SQLite SEMENTARA (file di folder temp) melalui
environment variable BIOSKOP_DB, sehingga database asli data/bioskop.db
tidak pernah tersentuh/terhapus saat pengujian.
"""

import os
import tempfile
import unittest


class DBTestCase(unittest.TestCase):
    def setUp(self):
        # Folder & file database sementara untuk satu test.
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_bioskop.db")
        os.environ["BIOSKOP_DB"] = self.db_path

        import database
        self.db = database
        database.init_db()

    def tearDown(self):
        # Kembalikan environment seperti semula lalu hapus file sementara.
        os.environ.pop("BIOSKOP_DB", None)
        self.tmpdir.cleanup()

    # ---- helper singkat untuk dipakai test lain ----
    def jadwal_pertama(self):
        """Mengembalikan dict jadwal pertama dari data seed."""
        import jadwal
        return jadwal.get_all_jadwal()[0]

    def admin_id(self):
        return 1

    def pelanggan_id(self):
        return 2  # user 'budi' hasil seed

    def pesan(self, jadwal_id, kursi, user_id=None, promo=None, metode="Tunai",
              uang=500000):
        """Helper membuat satu pemesanan lewat service tiket."""
        import tiket
        return tiket.buat_pemesanan(
            user_id or self.pelanggan_id(), jadwal_id, kursi,
            kode_promo=promo, metode_bayar=metode, uang_bayar=uang)
