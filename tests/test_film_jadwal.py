"""
tests/test_film_jadwal.py
=========================
Pengujian master data: film.py (CRUD film) dan jadwal.py (studio + jadwal).
"""

from tests.base import DBTestCase
import film
import jadwal
from errors import FilmError, JadwalError


class TestFilm(DBTestCase):
    def test_seed_berisi_empat_film(self):
        semua = film.get_all_films()
        self.assertEqual(len(semua), 4)
        self.assertEqual(semua[0]["judul"], "Avengers: Endgame")

    def test_pencarian_judul_dan_filter_genre(self):
        self.assertEqual(len(film.cari_film("avengers")), 1)
        self.assertEqual(len(film.cari_film("", "Animation")), 1)
        self.assertEqual(film.cari_film("", "Animation")[0]["judul"], "Frozen II")
        self.assertEqual(film.cari_film("tidak ada"), [])
        self.assertIn("Horror", film.get_genres())

    def test_tambah_ubah_dan_hapus_film_tanpa_jadwal(self):
        fid = film.add_film("Film Baru", "Drama", 120, 7.5, "Sinopsis singkat")
        data = film.get_film_by_id(fid)
        self.assertEqual(data["judul"], "Film Baru")
        self.assertEqual(data["rating"], 7.5)

        film.update_film(fid, "Film Baru Revisi", "Komedi", 100, 8.0, "Sinopsis baru")
        data = film.get_film_by_id(fid)
        self.assertEqual(data["judul"], "Film Baru Revisi")
        self.assertEqual(data["genre"], "Komedi")
        self.assertEqual(data["durasi"], 100)

        film.delete_film(fid)
        self.assertIsNone(film.get_film_by_id(fid))

    def test_validasi_input_film(self):
        with self.assertRaises(FilmError):
            film.add_film("", "Action", 100, 7, "")
        with self.assertRaises(FilmError):
            film.add_film("Judul", "", 100, 7, "")
        with self.assertRaises(FilmError):
            film.add_film("Judul", "Action", 0, 7, "")
        with self.assertRaises(FilmError):
            film.add_film("Judul", "Action", "abc", 7, "")
        with self.assertRaises(FilmError):
            film.add_film("Judul", "Action", 100, 11, "")
        with self.assertRaises(FilmError):
            film.update_film(999, "X", "Action", 100, 7, "")

    def test_film_yang_punya_jadwal_tidak_bisa_dihapus(self):
        with self.assertRaises(FilmError):
            film.delete_film(1)  # film seed sudah punya jadwal

    def test_film_dengan_riwayat_pemesanan_tidak_bisa_dihapus(self):
        fid = film.add_film("Film Riwayat", "Drama", 90, 7.0, "")
        jid = jadwal.tambah_jadwal(fid, 1, "2031-02-03", "10:00", 30000)
        self.pesan(jid, ["A1"])
        with self.assertRaises(FilmError):
            film.delete_film(fid)


class TestJadwalDanStudio(DBTestCase):
    def test_seed_jadwal_lengkap_dengan_kursi(self):
        semua = jadwal.get_all_jadwal()
        self.assertGreaterEqual(len(semua), 7)
        # Ambil jadwal milik film id 1 (Avengers), bukan baris pertama (urut tanggal).
        j1 = [j for j in semua if j["film_id"] == 1][0]
        self.assertEqual(j1["judul"], "Avengers: Endgame")
        self.assertEqual(j1["studio"], "Studio 1")
        self.assertEqual(j1["total_kursi"], 36)
        self.assertEqual(j1["sisa_kursi"], 36)

    def test_tambah_jadwal_membuat_kursi_sesuai_ukuran_studio(self):
        fid = film.add_film("Film Uji", "Action", 100, 7.0, "")
        jid = jadwal.tambah_jadwal(fid, 2, "2031-01-01", "10:00", 55000)
        j = jadwal.get_jadwal_by_id(jid)
        self.assertEqual(j["total_kursi"], 40)  # Studio 2 = 5 x 8
        self.assertEqual(j["studio"], "Studio 2")
        koneksi = self.db.get_connection()
        nomor = [b["nomor_kursi"] for b in koneksi.execute(
            "SELECT nomor_kursi FROM kursi WHERE jadwal_id=? ORDER BY id", (jid,))]
        koneksi.close()
        self.assertEqual(len(nomor), 40)
        self.assertEqual(nomor[0], "A1")
        self.assertEqual(nomor[-1], "E8")

    def test_jadwal_bentrok_studio_ditolak(self):
        fid1 = film.add_film("A", "Action", 100, 7, "")
        fid2 = film.add_film("B", "Action", 100, 7, "")
        jadwal.tambah_jadwal(fid1, 1, "2031-03-03", "18:00", 40000)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid2, 1, "2031-03-03", "18:00", 40000)
        # studio berbeda di waktu sama boleh
        jid = jadwal.tambah_jadwal(fid2, 2, "2031-03-03", "18:00", 40000)
        self.assertTrue(jid > 0)

    def test_validasi_tanggal_jam_dan_harga(self):
        fid = film.add_film("Validasi", "Drama", 90, 7, "")
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid, 1, "2031-13-40", "10:00", 10000)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid, 1, "besok", "10:00", 10000)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid, 1, "2031-04-04", "25:00", 10000)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid, 1, "2031-04-04", "10:00", 0)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(9999, 1, "2031-04-04", "10:00", 10000)
        with self.assertRaises(JadwalError):
            jadwal.tambah_jadwal(fid, 9999, "2031-04-04", "10:00", 10000)

    def test_update_jadwal_hanya_sebelum_ada_pemesanan(self):
        fid = film.add_film("Update Jadwal", "Drama", 90, 7, "")
        jid = jadwal.tambah_jadwal(fid, 1, "2031-05-05", "10:00", 30000)
        jadwal.update_jadwal(jid, "2031-05-05", "11:30", 35000)
        j = jadwal.get_jadwal_by_id(jid)
        self.assertEqual(j["jam"], "11:30")
        self.assertEqual(j["harga"], 35000)

        self.pesan(jid, ["B2"])
        with self.assertRaises(JadwalError):
            jadwal.update_jadwal(jid, "2031-05-05", "12:00", 40000)

    def test_hapus_jadwal_mengembalikan_atau_menolak(self):
        fid = film.add_film("Hapus Jadwal", "Drama", 90, 7, "")
        jid = jadwal.tambah_jadwal(fid, 1, "2031-06-06", "10:00", 30000)
        jadwal.hapus_jadwal(jid)
        self.assertIsNone(jadwal.get_jadwal_by_id(jid))
        koneksi = self.db.get_connection()
        sisa = koneksi.execute(
            "SELECT COUNT(*) FROM kursi WHERE jadwal_id=?", (jid,)).fetchone()[0]
        koneksi.close()
        self.assertEqual(sisa, 0)  # kursi terhapus otomatis (cascade)

        jid2 = jadwal.tambah_jadwal(fid, 1, "2031-06-07", "10:00", 30000)
        self.pesan(jid2, ["A1"])
        with self.assertRaises(JadwalError):
            jadwal.hapus_jadwal(jid2)

    def test_crud_studio_dan_proteksi(self):
        sid = jadwal.tambah_studio("Studio 3", 3, 4)
        data = jadwal.get_studio_by_id(sid)
        self.assertEqual(data["nama"], "Studio 3")
        self.assertEqual(jadwal.hitung_kapasitas(sid), 12)
        with self.assertRaises(JadwalError):
            jadwal.tambah_studio("Studio 3", 2, 2)  # nama kembar
        with self.assertRaises(JadwalError):
            jadwal.tambah_studio("Studio X", 0, 5)  # baris tidak valid

        jadwal.update_studio(sid, "Studio Tiga", 3, 4)
        self.assertEqual(jadwal.get_studio_by_id(sid)["nama"], "Studio Tiga")

        fid = film.add_film("Film Studio", "Drama", 90, 7, "")
        jadwal.tambah_jadwal(fid, sid, "2031-07-07", "10:00", 25000)
        # ukuran tidak boleh diubah saat studio dipakai jadwal
        with self.assertRaises(JadwalError):
            jadwal.update_studio(sid, "Studio Tiga", 4, 4)
        # studio yang masih dipakai jadwal tidak bisa dihapus
        with self.assertRaises(JadwalError):
            jadwal.hapus_studio(sid)

        sid2 = jadwal.tambah_studio("Studio 4", 2, 2)
        jadwal.hapus_studio(sid2)
        self.assertIsNone(jadwal.get_studio_by_id(sid2))
