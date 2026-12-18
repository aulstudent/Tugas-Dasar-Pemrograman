"""
view_auth.py
============
Halaman LOGIN dan REGISTRASI (tampilan untuk auth.py).

Konsep tampilan:
- `app.clear()` menghapus isi jendela, lalu halaman dibangun ulang.
- `.place(relx=0.5, rely=0.5, anchor="center")` menaruh kartu tepat di tengah.
- StringVar / Entry.get() mengambil teks yang diketik pengguna.
- Tombol "Masuk" memanggil auth.login(); jika gagal -> pesan error.

Akun demo hasil seed database:
- admin / admin123  (role admin)
- aul / aul123, shohib / shohib123, ilham / ilham123,
  fadil / fadil123, raka / raka123  (role pelanggan)

PIC: Aul (login & registrasi)
"""

import tkinter as tk
from tkinter import messagebox

import auth
import ui
from errors import AuthError


def _bidang(induk, label, show=None):
    """Membuat satu baris form: label di kiri, Entry di kanan. Returns Entry."""
    baris = tk.Frame(induk, bg=ui.CARD)
    baris.pack(fill="x", pady=5)
    tk.Label(baris, text=label, font=("Arial", 10), fg=ui.MUTED, bg=ui.CARD,
             width=14, anchor="w").pack(side="left")
    ent = ui.entri(baris, lebar=24, show=show) if show else ui.entri(baris, lebar=24)
    ent.pack(side="left", padx=(6, 0), ipady=4)
    return ent


def tampilkan_login(app):
    """Halaman login: username + password, tombol masuk & daftar."""
    app.clear()

    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True)

    kartu = ui.kartu(wadah)
    kartu.place(relx=0.5, rely=0.5, anchor="center", width=450, height=540)
    isi = tk.Frame(kartu, bg=ui.CARD)
    isi.pack(fill="both", expand=True, padx=30, pady=24)

    tk.Label(isi, text="CINEMA XXI", font=("Arial", 22, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).pack()
    tk.Label(isi, text="Sistem Pemesanan Tiket Bioskop",
             font=("Arial", 10), fg=ui.MUTED, bg=ui.CARD).pack(pady=(2, 18))
    tk.Label(isi, text="Masuk ke Akun", font=("Arial", 12, "bold"),
             fg=ui.TEXT, bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    ent_username = _bidang(isi, "Username")
    ent_password = _bidang(isi, "Password", show="*")

    pesan_var = tk.StringVar(value="")
    tk.Label(isi, textvariable=pesan_var, font=("Arial", 9),
             fg=ui.DANGER, bg=ui.CARD, wraplength=360, justify="left").pack(
        anchor="w", pady=(4, 0))

    def masuk(event=None):
        """Ambil isi Entry lalu coba login lewat auth.login()."""
        try:
            user = auth.login(ent_username.get(), ent_password.get())
        except AuthError as e:
            pesan_var.set(str(e))
            return
        app.user = user                    # simpan sesi login
        app.show_dashboard()               # pindah ke halaman utama

    # Tekan Enter di kolom password = klik Masuk.
    ent_password.bind("<Return>", masuk)
    ent_username.bind("<Return>", lambda e: ent_password.focus_set())

    ui.tombol(isi, "Masuk", masuk, lebar=28, pady=8).pack(pady=(14, 6))
    ui.tombol(isi, "Daftar Pelanggan Baru", app.show_register,
              warna=ui.PRIMARY, gaya="outline", lebar=28, pady=6,
              ukuran=9).pack(pady=(0, 14))

    # Kotak info akun demo (membantu saat presentasi/evaluasi).
    info = tk.Frame(isi, bg=ui.BG, highlightbackground=ui.CARD_BORDER,
                    highlightthickness=1)
    info.pack(fill="x", pady=(4, 0))
    tk.Label(info, text="Akun demo:", font=("Arial", 9, "bold"),
             fg=ui.WARNING, bg=ui.BG).pack(anchor="w", padx=10, pady=(6, 0))
    tk.Label(info, text="Admin: admin / admin123\n"
                        "Pelanggan: Aul / aul123, Shohib / shohib123,\n"
                        "Ilham / ilham123, Fadil / fadil123, Raka / raka123",
             font=("Arial", 9), fg=ui.MUTED, bg=ui.BG,
             justify="left").pack(anchor="w", padx=10, pady=(2, 6))


def tampilkan_register(app):
    """Halaman pendaftaran pelanggan baru."""
    app.clear()

    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True)

    kartu = ui.kartu(wadah)
    kartu.place(relx=0.5, rely=0.5, anchor="center", width=450, height=610)
    isi = tk.Frame(kartu, bg=ui.CARD)
    isi.pack(fill="both", expand=True, padx=30, pady=22)

    tk.Label(isi, text="Daftar Pelanggan", font=("Arial", 18, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).pack()
    tk.Label(isi, text="Buat akun untuk memesan tiket bioskop",
             font=("Arial", 10), fg=ui.MUTED, bg=ui.CARD).pack(pady=(2, 14))

    ent_nama = _bidang(isi, "Nama Lengkap")
    ent_username = _bidang(isi, "Username")
    ent_password = _bidang(isi, "Password", show="*")
    ent_ulang = _bidang(isi, "Ulangi Password", show="*")

    tk.Label(isi, text="Username 3-20 karakter (huruf kecil, angka, titik, _). "
                       "Password minimal 6 karakter.",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD, wraplength=360,
             justify="left").pack(anchor="w", pady=(4, 0))

    def daftar(event=None):
        if ent_password.get() != ent_ulang.get():
            messagebox.showwarning("Peringatan", "Konfirmasi password tidak sama.")
            return
        try:
            akun = auth.register(ent_nama.get(), ent_username.get(),
                                 ent_password.get())
        except AuthError as e:
            messagebox.showerror("Registrasi gagal", str(e))
            return
        messagebox.showinfo("Berhasil",
                            f"Akun '{akun['username']}' berhasil dibuat. "
                            "Silakan masuk.")
        app.show_login()

    ent_ulang.bind("<Return>", daftar)

    ui.tombol(isi, "Daftar", daftar, warna=ui.SUCCESS,
              lebar=28, pady=8).pack(pady=(16, 6))
    ui.tombol(isi, "Kembali ke Login", app.show_login, warna=ui.ABU_TOMBOL,
              gaya="outline", lebar=28, pady=6, ukuran=9).pack()
