"""
view_film.py
============
Tampilan terkait FILM & JADWAL:
1. tampilkan_dashboard()      -> halaman utama: kartu film + pencarian/filter
2. tampilkan_pilih_jadwal()   -> daftar jadwal tayang sebuah film
3. tampilkan_kelola_film()    -> admin: CRUD film
4. tampilkan_kelola_studio()  -> admin: CRUD studio
5. tampilkan_kelola_jadwal()  -> admin: CRUD jadwal (kursi dibuat otomatis)

Konsep tampilan:
- Kartu film dibuat dari Frame (ui.kartu) + poster (tk.PhotoImage) + Label info.
- Daftar film & daftar jadwal ditaruh di `ui.area_scroll()` agar bisa digulir
  bila datanya banyak.
- Form admin memakai `grid()` agar rapi baris/kolom; tabel memakai Treeview.
- Semua aksi memanggil fungsi di film.py / jadwal.py, lalu menangkap AppError
  untuk menampilkan pesan kesalahan yang ramah.

PIC: Fadil (dashboard film, pilih jadwal, admin film/studio/jadwal)
"""

import tkinter as tk
from tkinter import messagebox

import film
import jadwal
import ui
from errors import AppError


# ============================ DASHBOARD ============================

def tampilkan_dashboard(app, keyword="", genre=None):
    """Halaman utama berisi kartu semua film + kolom pencarian & filter genre."""
    if not app.pastikan_login():
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    # ---------- Header: judul kiri, tombol navigasi kanan ----------
    header = tk.Frame(wadah, bg=ui.BG)
    header.pack(fill="x", pady=(0, 8))
    kiri = tk.Frame(header, bg=ui.BG)
    kiri.pack(side="left")
    tk.Label(kiri, text="CINEMA XXI", font=("Arial", 22, "bold"),
             fg=ui.PRIMARY, bg=ui.BG).pack(anchor="w")
    tk.Label(kiri, text=f"Selamat datang, {app.user['nama']} ({app.user['role']})",
             font=("Arial", 9), fg=ui.MUTED, bg=ui.BG).pack(anchor="w")

    nav = tk.Frame(header, bg=ui.BG)
    nav.pack(side="right")
    ui.tombol(nav, "Riwayat", app.show_riwayat, warna=ui.WARNING,
              gaya="outline", ukuran=9, pady=6).pack(side="left", padx=4)
    ui.tombol(nav, "Keluar", app.logout, warna=ui.DANGER,
              gaya="outline", ukuran=9, pady=6).pack(side="left", padx=4)

    # ---------- Menu khusus admin (baris kedua) ----------
    if app.user["role"] == "admin":
        menu = tk.Frame(wadah, bg=ui.BG)
        menu.pack(fill="x", pady=(0, 8))
        tk.Label(menu, text="Menu Admin:", font=("Arial", 9, "bold"),
                 fg=ui.MUTED, bg=ui.BG).pack(side="left", padx=(0, 8))
        for teks, perintah, warna in [
            ("Kelola Film", app.show_kelola_film, ui.SUCCESS),
            ("Kelola Studio", app.show_kelola_studio, ui.PRIMARY),
            ("Kelola Jadwal", app.show_kelola_jadwal, ui.PRIMARY),
            ("Kelola Promo", app.show_kelola_promo, ui.WARNING),
            ("Laporan", app.show_laporan, ui.SUCCESS),
        ]:
            ui.tombol(menu, teks, perintah, warna=warna, gaya="outline",
                      ukuran=9, pady=5, padx=10).pack(side="left", padx=4)

    # ---------- Baris pencarian: kata kunci + genre ----------
    kotak_cari = ui.kartu(wadah)
    kotak_cari.pack(fill="x", pady=(0, 10))
    baris = tk.Frame(kotak_cari, bg=ui.CARD)
    baris.pack(fill="x", padx=14, pady=8)

    tk.Label(baris, text="Cari judul:", font=("Arial", 10),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left")
    ent_cari = ui.entri(baris, lebar=24)
    ent_cari.insert(0, keyword or "")
    ent_cari.pack(side="left", padx=(6, 12), ipady=3)

    tk.Label(baris, text="Genre:", font=("Arial", 10),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left")
    daftar_genre = ["Semua"] + film.get_genres()
    cb_genre = ui.combo(baris, daftar_genre, lebar=14)
    genre_awal = genre if genre in daftar_genre else "Semua"
    cb_genre.set(genre_awal)
    cb_genre.pack(side="left", padx=(6, 12))

    def terapkan(event=None):
        app.show_dashboard(ent_cari.get(), cb_genre.get())

    ui.tombol(baris, "Cari", terapkan, lebar=7, pady=5,
              ukuran=9).pack(side="left", padx=(0, 6))
    ui.tombol(baris, "Reset", lambda: app.show_dashboard(), warna=ui.ABU_TOMBOL,
              lebar=7, pady=5, ukuran=9).pack(side="left")
    ent_cari.bind("<Return>", terapkan)

    # ---------- Daftar film dalam area yang bisa di-scroll ----------
    genre_filter = None if genre_awal == "Semua" else genre_awal
    daftar_film = film.cari_film(ent_cari.get(), genre_filter)

    judul_bagian = "HASIL PENCARIAN" if (keyword or genre_filter) else "SEDANG TAYANG"
    tk.Label(wadah, text=f"{judul_bagian}  ({len(daftar_film)} film)",
             font=("Arial", 12, "bold"), fg=ui.TEXT,
             bg=ui.BG).pack(anchor="w", pady=(0, 6))

    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True)

    if not daftar_film:
        tk.Label(dalam, text="Film tidak ditemukan. Coba kata kunci lain.",
                 font=("Arial", 11), fg=ui.MUTED, bg=ui.BG).pack(pady=40)
        return

    dalam.columnconfigure(0, weight=1)
    dalam.columnconfigure(1, weight=1)
    for idx, f in enumerate(daftar_film):
        _kartu_film(app, dalam, f, idx // 2, idx % 2)


def _kartu_film(app, induk, f, baris, kolom):
    """Membuat SATU kartu film: poster kiri + info kanan + tombol jadwal."""
    kartu = ui.kartu(induk, width=465, height=230)
    kartu.grid(row=baris, column=kolom, padx=8, pady=7, sticky="nsew")
    kartu.grid_propagate(False)          # kunci tinggi kartu agar seragam

    poster = app.muat_poster(f["id"])
    if poster is not None:
        lbl_poster = tk.Label(kartu, image=poster, bg=ui.CARD, bd=0)
        lbl_poster.image = poster        # simpan referensi agar gambar tidak hilang
        lbl_poster.place(x=12, y=12)

    # Area info mengisi sisa lebar kartu di kanan poster (mulai x=176).
    info = tk.Frame(kartu, bg=ui.CARD)
    info.place(x=176, y=12, relwidth=1, width=-188)

    tk.Label(info, text=f["judul"], font=("Arial", 12, "bold"),
             fg=ui.TEXT, bg=ui.CARD, anchor="w", wraplength=260,
             justify="left").pack(fill="x")
    tk.Label(info, text=f"{f['genre']}  •  {f['durasi']} menit  •  Rating {f['rating']}",
             font=("Arial", 9, "bold"), fg=ui.PRIMARY, bg=ui.CARD,
             anchor="w").pack(fill="x", pady=(4, 2))

    sinopsis = f["sinopsis"] or "-"
    if len(sinopsis) > 95:
        sinopsis = sinopsis[:92] + "..."
    tk.Label(info, text=sinopsis, font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD,
             anchor="w", wraplength=255, justify="left").pack(fill="x", pady=(2, 0))

    # Tombol di sudut kanan bawah kartu. `fid=f["id"]` mengikat id film
    # pada lambda (tanpa ini semua tombol akan memakai id film terakhir).
    ui.tombol(kartu, "Lihat Jadwal",
              lambda fid=f["id"]: app.show_jadwal(fid),
              lebar=13, pady=5, ukuran=9).place(relx=1.0, rely=1.0,
                                                x=-12, y=-10, anchor="se")


# ============================ PILIH JADWAL ============================

def tampilkan_pilih_jadwal(app, film_id):
    """Menampilkan daftar jadwal tayang untuk satu film."""
    if not app.pastikan_login():
        return
    f = film.get_film_by_id(film_id)
    if f is None:
        messagebox.showerror("Error", "Film tidak ditemukan.")
        app.show_dashboard()
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "PILIH JADWAL", f["judul"])
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True)

    # Kartu informasi film.
    info = ui.kartu(dalam)
    info.pack(fill="x", pady=(0, 10))
    isi = tk.Frame(info, bg=ui.CARD)
    isi.pack(fill="x", padx=16, pady=10)
    tk.Label(isi, text=f["judul"], font=("Arial", 14, "bold"),
             fg=ui.TEXT, bg=ui.CARD).pack(anchor="w")
    tk.Label(isi, text=f"{f['genre']}  •  {f['durasi']} menit  •  Rating {f['rating']}",
             font=("Arial", 9, "bold"), fg=ui.PRIMARY,
             bg=ui.CARD).pack(anchor="w", pady=(2, 4))
    tk.Label(isi, text=f["sinopsis"] or "-", font=("Arial", 9), fg=ui.MUTED,
             bg=ui.CARD, wraplength=860, justify="left").pack(anchor="w")

    daftar = jadwal.get_all_jadwal(film_id=film_id)
    if not daftar:
        tk.Label(dalam, text="Belum ada jadwal tayang untuk film ini.",
                 font=("Arial", 11), fg=ui.MUTED, bg=ui.BG).pack(pady=30)
        return

    for j in daftar:
        baris = ui.kartu(dalam)
        baris.pack(fill="x", pady=4)
        isi_baris = tk.Frame(baris, bg=ui.CARD)
        isi_baris.pack(fill="x", padx=16, pady=8)

        kiri = tk.Frame(isi_baris, bg=ui.CARD)
        kiri.pack(side="left")
        tk.Label(kiri, text=f"{j['tanggal']}  •  {j['jam']}",
                 font=("Arial", 12, "bold"), fg=ui.TEXT,
                 bg=ui.CARD).pack(anchor="w")
        tk.Label(kiri, text=f"{j['studio']}  •  Sisa {j['sisa_kursi']} dari "
                            f"{j['total_kursi']} kursi",
                 font=("Arial", 9), fg=ui.MUTED, bg=ui.CARD).pack(anchor="w")

        kanan = tk.Frame(isi_baris, bg=ui.CARD)
        kanan.pack(side="right")
        tk.Label(kanan, text=f"Rp {j['harga']:,}", font=("Arial", 13, "bold"),
                 fg=ui.SUCCESS, bg=ui.CARD).pack(side="left", padx=(0, 14))
        if j["sisa_kursi"] > 0:
            ui.tombol(kanan, "Pilih Kursi",
                      lambda jid=j["id"]: app.show_kursi(jid),
                      lebar=13, pady=6, ukuran=9).pack(side="left")
        else:
            tk.Label(kanan, text="KURSI PENUH", font=("Arial", 10, "bold"),
                     fg=ui.DANGER, bg=ui.CARD).pack(side="left")


# ============================ ADMIN: KELOLA FILM ============================

def _label_form(induk, teks, baris, kolom):
    """Label kecil untuk form grid (kolom genap)."""
    lbl = tk.Label(induk, text=teks, font=("Arial", 9), fg=ui.MUTED,
                   bg=ui.CARD, anchor="w")
    lbl.grid(row=baris, column=kolom, sticky="w", padx=(0, 6), pady=4)
    return lbl


def tampilkan_kelola_film(app):
    """Halaman admin: tambah, ubah (pilih baris), hapus film."""
    if not app.pastikan_login(admin=True):
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "KELOLA FILM")
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    # ---------- Form film (2 kolom field + sinopsis penuh) ----------
    form_card = ui.kartu(wadah)
    form_card.pack(fill="x", pady=(0, 12))
    form = tk.Frame(form_card, bg=ui.CARD)
    form.pack(fill="x", padx=18, pady=12)

    _label_form(form, "Judul", 0, 0)
    e_judul = ui.entri(form, lebar=28)
    e_judul.grid(row=0, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Genre", 0, 2)
    e_genre = ui.entri(form, lebar=16)
    e_genre.grid(row=0, column=3, sticky="w", pady=4, ipady=3)

    _label_form(form, "Durasi (menit)", 1, 0)
    e_durasi = ui.entri(form, lebar=10)
    e_durasi.grid(row=1, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Rating (0-10)", 1, 2)
    e_rating = ui.entri(form, lebar=10)
    e_rating.grid(row=1, column=3, sticky="w", pady=4, ipady=3)

    _label_form(form, "Sinopsis", 2, 0)
    e_sinopsis = ui.entri(form, lebar=70)
    e_sinopsis.grid(row=2, column=1, columnspan=3, sticky="we",
                    padx=(0, 4), pady=4, ipady=3)

    daftar_entri = [e_judul, e_genre, e_durasi, e_rating, e_sinopsis]
    dipilih = {"id": None}

    # ---------- Tabel film ----------
    kartu_tabel = ui.kartu(wadah)
    kartu_tabel.pack(fill="both", expand=True)
    dalam = tk.Frame(kartu_tabel, bg=ui.CARD)
    dalam.pack(fill="both", expand=True, padx=14, pady=12)
    tk.Label(dalam, text="Daftar Film (klik baris untuk mengubah)",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    kolom = ("ID", "Judul", "Genre", "Durasi", "Rating")
    bingkai, pohon = ui.tabel(
        dalam, kolom, lebar={"ID": 50, "Judul": 330, "Genre": 150,
                             "Durasi": 90, "Rating": 80}, tinggi=8)
    bingkai.pack(fill="both", expand=True)

    def refresh():
        """Memuat ulang tabel dari database."""
        for item in pohon.get_children():
            pohon.delete(item)
        for f in film.get_all_films():
            pohon.insert("", "end", iid=str(f["id"]),
                         values=(f["id"], f["judul"], f["genre"],
                                 f["durasi"], f["rating"]))

    def bersihkan():
        for e in daftar_entri:
            e.delete(0, tk.END)
        dipilih["id"] = None
        if pohon.selection():
            pohon.selection_remove(pohon.selection())

    def saat_pilih(event=None):
        sel = pohon.selection()
        if not sel:
            return
        data = film.get_film_by_id(int(sel[0]))
        if data is None:
            return
        dipilih["id"] = data["id"]
        for e, nilai in zip(daftar_entri, [data["judul"], data["genre"],
                                           data["durasi"], data["rating"],
                                           data["sinopsis"]]):
            e.delete(0, tk.END)
            e.insert(0, str(nilai if nilai is not None else ""))

    def tambah():
        try:
            film.add_film(e_judul.get(), e_genre.get(), e_durasi.get(),
                          e_rating.get(), e_sinopsis.get())
        except AppError as e:
            messagebox.showerror("Gagal menambah film", str(e))
            return
        refresh()
        bersihkan()
        messagebox.showinfo("Berhasil", "Film berhasil ditambahkan.")

    def ubah():
        if dipilih["id"] is None:
            messagebox.showwarning("Peringatan", "Pilih film di tabel dulu.")
            return
        try:
            film.update_film(dipilih["id"], e_judul.get(), e_genre.get(),
                             e_durasi.get(), e_rating.get(), e_sinopsis.get())
        except AppError as e:
            messagebox.showerror("Gagal mengubah film", str(e))
            return
        refresh()
        bersihkan()
        messagebox.showinfo("Berhasil", "Data film berhasil diubah.")

    def hapus():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih film di tabel dulu.")
            return
        fid = int(sel[0])
        judul = pohon.item(sel[0], "values")[1]
        if not messagebox.askyesno("Konfirmasi", f"Hapus film '{judul}'?"):
            return
        try:
            film.delete_film(fid)
        except AppError as e:
            messagebox.showerror("Gagal menghapus film", str(e))
            return
        refresh()
        bersihkan()

    aksi = tk.Frame(form, bg=ui.CARD)
    aksi.grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 0))
    ui.tombol(aksi, "Tambah Film", tambah, warna=ui.SUCCESS, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Ubah Terpilih", ubah, warna=ui.WARNING, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Hapus Terpilih", hapus, warna=ui.DANGER, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Bersihkan Form", bersihkan, warna=ui.ABU_TOMBOL,
              lebar=13, pady=6, ukuran=9).pack(side="left")

    pohon.bind("<<TreeviewSelect>>", saat_pilih)
    refresh()


# ============================ ADMIN: KELOLA STUDIO ============================

def tampilkan_kelola_studio(app):
    """Halaman admin: CRUD studio (nama + ukuran baris x kolom)."""
    if not app.pastikan_login(admin=True):
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)
    head = ui.header(wadah, "KELOLA STUDIO")
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    form_card = ui.kartu(wadah)
    form_card.pack(fill="x", pady=(0, 12))
    form = tk.Frame(form_card, bg=ui.CARD)
    form.pack(fill="x", padx=18, pady=12)

    _label_form(form, "Nama Studio", 0, 0)
    e_nama = ui.entri(form, lebar=24)
    e_nama.grid(row=0, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Baris (1-26)", 0, 2)
    e_baris = ui.entri(form, lebar=8)
    e_baris.grid(row=0, column=3, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Kolom (1-20)", 0, 4)
    e_kolom = ui.entri(form, lebar=8)
    e_kolom.grid(row=0, column=5, sticky="w", pady=4, ipady=3)

    tk.Label(form, text="Ukuran studio hanya bisa diubah bila studio belum dipakai jadwal.",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).grid(
        row=1, column=0, columnspan=6, sticky="w", pady=(2, 0))

    kartu_tabel = ui.kartu(wadah)
    kartu_tabel.pack(fill="both", expand=True)
    dalam = tk.Frame(kartu_tabel, bg=ui.CARD)
    dalam.pack(fill="both", expand=True, padx=14, pady=12)
    tk.Label(dalam, text="Daftar Studio (klik baris untuk mengubah)",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    kolom = ("ID", "Nama Studio", "Baris", "Kolom", "Kapasitas")
    bingkai, pohon = ui.tabel(
        dalam, kolom, lebar={"ID": 60, "Nama Studio": 260, "Baris": 90,
                             "Kolom": 90, "Kapasitas": 110}, tinggi=8)
    bingkai.pack(fill="both", expand=True)

    def refresh():
        for item in pohon.get_children():
            pohon.delete(item)
        for s in jadwal.get_all_studio():
            pohon.insert("", "end", iid=str(s["id"]),
                         values=(s["id"], s["nama"], s["baris"], s["kolom"],
                                 s["baris"] * s["kolom"]))

    def bersihkan():
        for e in (e_nama, e_baris, e_kolom):
            e.delete(0, tk.END)
        if pohon.selection():
            pohon.selection_remove(pohon.selection())

    def saat_pilih(event=None):
        sel = pohon.selection()
        if not sel:
            return
        data = jadwal.get_studio_by_id(int(sel[0]))
        if data is None:
            return
        for e, nilai in zip((e_nama, e_baris, e_kolom),
                            (data["nama"], data["baris"], data["kolom"])):
            e.delete(0, tk.END)
            e.insert(0, str(nilai))

    def tambah():
        try:
            jadwal.tambah_studio(e_nama.get(), e_baris.get(), e_kolom.get())
        except AppError as e:
            messagebox.showerror("Gagal menambah studio", str(e))
            return
        refresh()
        bersihkan()

    def ubah():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih studio di tabel dulu.")
            return
        try:
            jadwal.update_studio(int(sel[0]), e_nama.get(), e_baris.get(),
                                 e_kolom.get())
        except AppError as e:
            messagebox.showerror("Gagal mengubah studio", str(e))
            return
        refresh()
        bersihkan()

    def hapus():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih studio di tabel dulu.")
            return
        nama = pohon.item(sel[0], "values")[1]
        if not messagebox.askyesno("Konfirmasi", f"Hapus studio '{nama}'?"):
            return
        try:
            jadwal.hapus_studio(int(sel[0]))
        except AppError as e:
            messagebox.showerror("Gagal menghapus studio", str(e))
            return
        refresh()
        bersihkan()

    aksi = tk.Frame(form, bg=ui.CARD)
    aksi.grid(row=2, column=0, columnspan=6, sticky="w", pady=(8, 0))
    ui.tombol(aksi, "Tambah Studio", tambah, warna=ui.SUCCESS, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Ubah Terpilih", ubah, warna=ui.WARNING, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Hapus Terpilih", hapus, warna=ui.DANGER, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Bersihkan Form", bersihkan, warna=ui.ABU_TOMBOL,
              lebar=13, pady=6, ukuran=9).pack(side="left")

    pohon.bind("<<TreeviewSelect>>", saat_pilih)
    refresh()


# ============================ ADMIN: KELOLA JADWAL ============================

def tampilkan_kelola_jadwal(app):
    """Halaman admin: tambah jadwal (kursi otomatis), ubah, hapus."""
    if not app.pastikan_login(admin=True):
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)
    head = ui.header(wadah, "KELOLA JADWAL")
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    # Peta pilihan dropdown -> id asli di database.
    daftar_film = film.get_all_films()
    daftar_studio = jadwal.get_all_studio()
    peta_film = {f"{f['id']} - {f['judul']}": f["id"] for f in daftar_film}
    peta_studio = {s["nama"]: s["id"] for s in daftar_studio}

    form_card = ui.kartu(wadah)
    form_card.pack(fill="x", pady=(0, 12))
    form = tk.Frame(form_card, bg=ui.CARD)
    form.pack(fill="x", padx=18, pady=12)

    _label_form(form, "Film", 0, 0)
    cb_film = ui.combo(form, list(peta_film.keys()), lebar=30)
    cb_film.grid(row=0, column=1, sticky="w", padx=(0, 18), pady=4)
    if peta_film:
        cb_film.current(0)
    _label_form(form, "Studio", 0, 2)
    cb_studio = ui.combo(form, list(peta_studio.keys()), lebar=14)
    cb_studio.grid(row=0, column=3, sticky="w", padx=(0, 18), pady=4)
    if peta_studio:
        cb_studio.current(0)

    _label_form(form, "Tanggal (YYYY-MM-DD)", 1, 0)
    e_tanggal = ui.entri(form, lebar=14)
    e_tanggal.grid(row=1, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Jam (HH:MM)", 1, 2)
    e_jam = ui.entri(form, lebar=8)
    e_jam.grid(row=1, column=3, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Harga (Rp)", 1, 4)
    e_harga = ui.entri(form, lebar=10)
    e_harga.grid(row=1, column=5, sticky="w", pady=4, ipady=3)

    tk.Label(form, text="Ubah jadwal hanya mengganti tanggal, jam, dan harga "
                        "(hanya jika belum ada pemesanan). Kursi dibuat otomatis.",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).grid(
        row=2, column=0, columnspan=6, sticky="w", pady=(2, 0))

    kartu_tabel = ui.kartu(wadah)
    kartu_tabel.pack(fill="both", expand=True)
    dalam = tk.Frame(kartu_tabel, bg=ui.CARD)
    dalam.pack(fill="both", expand=True, padx=14, pady=12)
    tk.Label(dalam, text="Daftar Jadwal (klik baris untuk mengubah)",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    kolom = ("ID", "Film", "Studio", "Tanggal", "Jam", "Harga", "Terjual")
    bingkai, pohon = ui.tabel(
        dalam, kolom, lebar={"ID": 45, "Film": 230, "Studio": 110,
                             "Tanggal": 110, "Jam": 70, "Harga": 100,
                             "Terjual": 80}, tinggi=8)
    bingkai.pack(fill="both", expand=True)

    def refresh():
        for item in pohon.get_children():
            pohon.delete(item)
        for j in jadwal.get_all_jadwal():
            pohon.insert("", "end", iid=str(j["id"]),
                         values=(j["id"], j["judul"], j["studio"], j["tanggal"],
                                 j["jam"], f"Rp {j['harga']:,}",
                                 f"{j['terjual']}/{j['total_kursi']}"))

    def bersihkan():
        for e in (e_tanggal, e_jam, e_harga):
            e.delete(0, tk.END)
        if pohon.selection():
            pohon.selection_remove(pohon.selection())

    def saat_pilih(event=None):
        sel = pohon.selection()
        if not sel:
            return
        data = jadwal.get_jadwal_by_id(int(sel[0]))
        if data is None:
            return
        for e, nilai in zip((e_tanggal, e_jam, e_harga),
                            (data["tanggal"], data["jam"], data["harga"])):
            e.delete(0, tk.END)
            e.insert(0, str(nilai))

    def tambah():
        fid = peta_film.get(cb_film.get())
        sid = peta_studio.get(cb_studio.get())
        if fid is None or sid is None:
            messagebox.showwarning("Peringatan", "Pilih film dan studio dulu.")
            return
        try:
            jadwal.tambah_jadwal(fid, sid, e_tanggal.get(), e_jam.get(),
                                 e_harga.get())
        except AppError as e:
            messagebox.showerror("Gagal menambah jadwal", str(e))
            return
        refresh()
        bersihkan()

    def ubah():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih jadwal di tabel dulu.")
            return
        try:
            jadwal.update_jadwal(int(sel[0]), e_tanggal.get(), e_jam.get(),
                                 e_harga.get())
        except AppError as e:
            messagebox.showerror("Gagal mengubah jadwal", str(e))
            return
        refresh()
        bersihkan()

    def hapus():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih jadwal di tabel dulu.")
            return
        judul = pohon.item(sel[0], "values")[1]
        if not messagebox.askyesno("Konfirmasi", f"Hapus jadwal film '{judul}'?"):
            return
        try:
            jadwal.hapus_jadwal(int(sel[0]))
        except AppError as e:
            messagebox.showerror("Gagal menghapus jadwal", str(e))
            return
        refresh()
        bersihkan()

    aksi = tk.Frame(form, bg=ui.CARD)
    aksi.grid(row=3, column=0, columnspan=6, sticky="w", pady=(8, 0))
    ui.tombol(aksi, "Tambah Jadwal", tambah, warna=ui.SUCCESS, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Ubah Terpilih", ubah, warna=ui.WARNING, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Hapus Terpilih", hapus, warna=ui.DANGER, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Bersihkan Form", bersihkan, warna=ui.ABU_TOMBOL,
              lebar=13, pady=6, ukuran=9).pack(side="left")

    pohon.bind("<<TreeviewSelect>>", saat_pilih)
    refresh()
