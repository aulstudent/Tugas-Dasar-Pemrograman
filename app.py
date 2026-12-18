"""
app.py
======
KELAS UTAMA APLIKASI (shell + router halaman + sesi login).

`BioskopApp` adalah "cetak biru" jendela aplikasi:
- Menyiapkan jendela Tk, tema tabel, dan database (init_db).
- Menyimpan user yang sedang login di `self.user` (None = belum login).
- Menyediakan metode `show_...()` sebagai ROUTER: memanggil fungsi tampilan
  yang sesuai dari file view_*.py. View tidak perlu saling import.

=== KENAPA IMPORT VIEW DI DALAM METHOD? ===
Agar tidak terjadi "circular import": modul view memakai `app` (objek) untuk
pindah halaman, sedangkan app memanggil fungsi view. Import di dalam method
membuat ketergantungan hanya terjadi saat halaman benar-benar dibuka.

Pembagian file tampilan:
- view_auth.py    : login & registrasi              (Aul)
- view_film.py    : dashboard, pilih jadwal, admin film/studio/jadwal (Fadil)
- view_booking.py : pilih kursi, checkout, struk    (Ilham)
- view_riwayat.py : riwayat & pembatalan            (Raka)
- view_admin.py   : kelola promo & laporan          (Shohib)

PIC: Aul (shell aplikasi, sesi login, router halaman)
"""

import os
import tkinter as tk
from tkinter import messagebox

import ui
from database import init_db

# Folder gambar poster: <folder proyek>/data/posters
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POSTER_DIR = os.path.join(BASE_DIR, "data", "posters")


class BioskopApp:

    def __init__(self, root):
        self.root = root
        self.root.title("CINEMA XXI - Sistem Pemesanan Tiket Bioskop")
        self.root.geometry("1040x740")
        self.root.configure(bg=ui.BG)
        self.root.minsize(980, 680)

        # Cache gambar poster: {film_id: PhotoImage}. Wajib disimpan agar
        # gambar tidak dihapus garbage collector dan tidak dibaca berulang.
        self._cache_poster = {}

        # Data sesi: dict user yang login {id, nama, username, role} atau None.
        self.user = None

        ui.atur_gaya_tabel()     # atur tema tabel ttk (sekali saja)
        init_db()                # siapkan database + seed jika masih kosong
        self.show_login()        # halaman pertama = login

    # ------------------------- UTILITAS -------------------------

    def clear(self):
        """Menghapus semua widget di jendela sebelum menggambar halaman baru."""
        for widget in self.root.winfo_children():
            widget.destroy()

    def muat_poster(self, film_id):
        """
        Memuat gambar poster film dari data/posters/film_<id>.png.
        Jika file tidak ada, pakai default.png. Jika gagal dibaca -> None.
        `.subsample(2, 2)` memperkecil gambar setengah agar tajam di layar Retina.
        """
        if film_id in self._cache_poster:
            return self._cache_poster[film_id]

        path = os.path.join(POSTER_DIR, f"film_{film_id}.png")
        if not os.path.exists(path):
            path = os.path.join(POSTER_DIR, "default.png")
        try:
            gambar = tk.PhotoImage(file=path)
            if gambar.width() > 200:
                gambar = gambar.subsample(2, 2)
        except Exception:
            gambar = None
        self._cache_poster[film_id] = gambar
        return gambar

    def pastikan_login(self, admin=False):
        """
        Penjaga halaman (guard):
        - Belum login -> lempar ke halaman login, return False.
        - Butuh admin tapi user bukan admin -> tampilkan peringatan, return False.
        - Selain itu -> True (halaman boleh ditampilkan).
        """
        if not self.user:
            self.show_login()
            return False
        if admin and self.user["role"] != "admin":
            messagebox.showwarning("Akses ditolak",
                                   "Halaman ini hanya untuk admin.")
            self.show_dashboard()
            return False
        return True

    # ------------------------- ROUTER HALAMAN -------------------------

    def show_login(self):
        from view_auth import tampilkan_login
        tampilkan_login(self)

    def show_register(self):
        from view_auth import tampilkan_register
        tampilkan_register(self)

    def logout(self):
        """Keluar akun: hapus sesi lalu kembali ke halaman login."""
        self.user = None
        self.show_login()

    # --- Pelanggan & umum (view_film) ---
    def show_dashboard(self, keyword="", genre=None):
        from view_film import tampilkan_dashboard
        tampilkan_dashboard(self, keyword, genre)

    def show_jadwal(self, film_id):
        from view_film import tampilkan_pilih_jadwal
        tampilkan_pilih_jadwal(self, film_id)

    # --- Halaman admin master data (view_film) ---
    def show_kelola_film(self):
        from view_film import tampilkan_kelola_film
        tampilkan_kelola_film(self)

    def show_kelola_studio(self):
        from view_film import tampilkan_kelola_studio
        tampilkan_kelola_studio(self)

    def show_kelola_jadwal(self):
        from view_film import tampilkan_kelola_jadwal
        tampilkan_kelola_jadwal(self)

    # --- Alur pemesanan (view_booking) ---
    def show_kursi(self, jadwal_id):
        from view_booking import tampilkan_pilih_kursi
        tampilkan_pilih_kursi(self, jadwal_id)

    def show_checkout(self, jadwal_id, daftar_kursi):
        from view_booking import tampilkan_checkout
        tampilkan_checkout(self, jadwal_id, daftar_kursi)

    def show_struk(self, pemesanan):
        from view_booking import tampilkan_struk
        tampilkan_struk(self, pemesanan)

    # --- Riwayat & pembatalan (view_riwayat) ---
    def show_riwayat(self):
        from view_riwayat import tampilkan_riwayat
        tampilkan_riwayat(self)

    # --- Admin promo & laporan (view_admin) ---
    def show_kelola_promo(self):
        from view_admin import tampilkan_kelola_promo
        tampilkan_kelola_promo(self)

    def show_laporan(self, dari=None, sampai=None):
        from view_admin import tampilkan_laporan
        tampilkan_laporan(self, dari, sampai)

    # ------------------------- LOOP UTAMA -------------------------

    def run(self):
        """Menjalankan loop utama Tkinter (jendela tetap terbuka)."""
        self.root.mainloop()
