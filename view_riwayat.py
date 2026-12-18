"""
view_riwayat.py
===============
Halaman RIWAYAT PEMESANAN & PEMBATALAN.

Aturan tampilan:
- Pelanggan hanya melihat riwayat MILIKNYA (`riwayat.riwayat_user`).
- Admin melihat riwayat SEMUA pelanggan (`riwayat.riwayat_semua`) dan kolom
  "Pemesan" ikut ditampilkan.
- Pencarian kode booking memakai `riwayat.cari_kode_booking(kode, user_id)`.
  Untuk pelanggan, user_id diisi id miliknya agar tidak bisa mengintip kode
  booking orang lain.
- Tabel menampilkan ringkasan; klik baris -> panel detail di bawah. Tombol
  "Batalkan Terpilih" memanggil `riwayat.batalkan_pemesanan()` (atomik:
  status jadi 'dibatalkan', kursi kembali tersedia, kuota promo dikembalikan).
- Refund bersifat SIMULASI sebesar total_bayar yang tercatat.

PIC: Raka (riwayat, pencarian kode booking, pembatalan)
"""

import tkinter as tk
from tkinter import messagebox

import riwayat
import ui
from errors import AppError


def _kursi_teks(data):
    """Mengubah kolom kursi (list atau teks) menjadi 'A1, A2' atau '-'."""
    kursi = data.get("kursi")
    if isinstance(kursi, (list, tuple)):
        return ", ".join(str(k) for k in kursi) or "-"
    return str(kursi) if kursi else "-"


def tampilkan_riwayat(app):
    """Halaman riwayat pemesanan (pelanggan: milik sendiri; admin: semua)."""
    if not app.pastikan_login():
        return

    id_user = app.user["id"]
    admin = app.user["role"] == "admin"
    app.clear()

    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(
        wadah, "RIWAYAT PEMESANAN",
        "Semua pelanggan (mode admin)" if admin else app.user["nama"])
    ui.tombol(head, "Kembali ke Dashboard", app.show_dashboard,
              warna=ui.ABU_TOMBOL, lebar=20, pady=6,
              ukuran=9).pack(side="right")

    # ---------- Kartu pencarian kode booking ----------
    kartu_cari = ui.kartu(wadah)
    kartu_cari.pack(fill="x", pady=(0, 10))
    baris_cari = tk.Frame(kartu_cari, bg=ui.CARD)
    baris_cari.pack(fill="x", padx=16, pady=10)

    tk.Label(baris_cari, text="Cari Kode Booking:", font=("Arial", 10),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left")
    e_cari = ui.entri(baris_cari, lebar=24)
    e_cari.pack(side="left", padx=(8, 10), ipady=4)

    lbl_info = tk.Label(baris_cari, text="", font=("Arial", 9),
                        fg=ui.MUTED, bg=ui.CARD, anchor="w")
    lbl_info.pack(side="left", padx=(8, 0))

    # ---------- Tabel riwayat ----------
    kartu_tabel = ui.kartu(wadah)
    kartu_tabel.pack(fill="both", expand=True)
    isi_tabel = tk.Frame(kartu_tabel, bg=ui.CARD)
    isi_tabel.pack(fill="both", expand=True, padx=14, pady=12)

    tk.Label(isi_tabel,
             text="Daftar Riwayat (klik satu baris untuk melihat detail)",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    if admin:
        kolom = ("ID", "Kode Booking", "Pemesan", "Film", "Kursi",
                 "Tayang", "Total", "Status")
        lebar = {"ID": 40, "Kode Booking": 155, "Pemesan": 110, "Film": 180,
                 "Kursi": 120, "Tayang": 110, "Total": 90, "Status": 80}
    else:
        kolom = ("ID", "Kode Booking", "Film", "Kursi", "Tayang", "Total",
                 "Status")
        lebar = {"ID": 40, "Kode Booking": 170, "Film": 250, "Kursi": 170,
                 "Tayang": 140, "Total": 110, "Status": 90}

    bingkai, pohon = ui.tabel(isi_tabel, kolom, lebar=lebar, tinggi=10)
    bingkai.pack(fill="both", expand=True)

    # ---------- Panel detail + aksi ----------
    kartu_detail = ui.kartu(wadah)
    kartu_detail.pack(fill="x", pady=(10, 0))
    isi_detail = tk.Frame(kartu_detail, bg=ui.CARD)
    isi_detail.pack(fill="x", padx=16, pady=10)

    lbl_detail = tk.Label(
        isi_detail,
        text="Pilih transaksi di tabel untuk melihat detail, lalu klik "
             "'Batalkan Terpilih' bila ingin membatalkan.",
        font=("Arial", 9), fg=ui.MUTED, bg=ui.CARD, anchor="w",
        justify="left", wraplength=920)
    lbl_detail.pack(fill="x", pady=(0, 8))

    # State halaman.
    state = {"kode": None, "peta": {}, "dipilih": None}

    def reset_detail():
        state["dipilih"] = None
        lbl_detail.config(
            text="Pilih transaksi di tabel untuk melihat detail, lalu klik "
                 "'Batalkan Terpilih' bila ingin membatalkan.",
            fg=ui.MUTED)

    def nilai_baris(p):
        """Nilai-nilai yang ditampilkan untuk satu baris tabel."""
        umum = {
            "ID": p["id"],
            "Kode Booking": p["kode_booking"],
            "Pemesan": p["nama_user"],
            "Film": p["judul"],
            "Kursi": _kursi_teks(p),
            "Tayang": f"{p['tanggal_tayang']} {p['jam']}",
            "Total": f"Rp {int(p['total_bayar']):,}",
            "Status": str(p["status"]).upper(),
        }
        return tuple(umum[k] for k in kolom)

    def muat(kode=None):
        """Mengisi ulang tabel: semua riwayat atau hasil pencarian kode."""
        for item in pohon.get_children():
            pohon.delete(item)
        state["peta"].clear()
        reset_detail()

        if kode:
            data = riwayat.cari_kode_booking(kode, None if admin else id_user)
            daftar = [data] if data else []
        else:
            daftar = (riwayat.riwayat_semua() if admin
                      else riwayat.riwayat_user(id_user))

        for p in daftar:
            state["peta"][p["id"]] = p
            pohon.insert("", "end", iid=str(p["id"]), values=nilai_baris(p))

        if kode and not daftar:
            lbl_info.config(
                text=f"Kode booking '{str(kode).upper()}' tidak ditemukan.",
                fg=ui.DANGER)
        elif kode:
            lbl_info.config(
                text=f"Menampilkan 1 transaksi untuk kode "
                     f"'{str(kode).upper()}'.",
                fg=ui.SUCCESS)
        else:
            lbl_info.config(
                text=f"Menampilkan {len(daftar)} transaksi.", fg=ui.MUTED)

    def saat_pilih(event=None):
        """Menampilkan detail transaksi yang barisnya diklik."""
        sel = pohon.selection()
        if not sel:
            reset_detail()
            return
        p = state["peta"].get(int(sel[0]))
        if p is None:
            reset_detail()
            return
        state["dipilih"] = p
        aktif = p["status"] == "aktif"
        if aktif:
            teks = (
                f"Kode {p['kode_booking']}  |  Pemesan: {p['nama_user']}  |  "
                f"Film: {p['judul']}  |  Kursi: {_kursi_teks(p)}  |  "
                f"Total: Rp {int(p['total_bayar']):,}  |  Status: AKTIF\n"
                f"Jika dibatalkan: kursi dikembalikan menjadi tersedia dan "
                f"refund simulasi Rp {int(p['total_bayar']):,}.")
            lbl_detail.config(text=teks, fg=ui.TEXT)
        else:
            teks = (
                f"Kode {p['kode_booking']}  |  Pemesan: {p['nama_user']}  |  "
                f"Film: {p['judul']}  |  Kursi: {_kursi_teks(p)}  |  "
                f"Total: Rp {int(p['total_bayar']):,}  |  Status: DIBATALKAN"
                f"  |  Waktu batal: {p.get('waktu_batal') or '-'}\n"
                "Transaksi ini sudah dibatalkan; kursi sudah tersedia kembali.")
            lbl_detail.config(text=teks, fg=ui.MUTED)

    def cari(event=None):
        kode = e_cari.get().strip()
        if not kode:
            messagebox.showwarning("Peringatan",
                                   "Masukkan kode booking yang dicari.")
            e_cari.focus_set()
            return
        state["kode"] = kode
        muat(kode)

    def tampilkan_semua():
        e_cari.delete(0, tk.END)
        state["kode"] = None
        muat()

    def batalkan():
        p = state["dipilih"]
        if p is None:
            messagebox.showwarning("Peringatan",
                                   "Pilih transaksi di tabel terlebih dahulu.")
            return
        if p["status"] != "aktif":
            messagebox.showinfo("Info", "Pemesanan ini sudah dibatalkan.")
            return

        pesan = (
            f"Batalkan pesanan {p['kode_booking']}?\n\n"
            f"Kursi {_kursi_teks(p)} akan dikembalikan menjadi tersedia.\n"
            f"Refund simulasi: Rp {int(p['total_bayar']):,}.")
        if not messagebox.askyesno("Konfirmasi Pembatalan", pesan):
            return

        try:
            hasil = riwayat.batalkan_pemesanan(
                p["id"], id_user, admin=admin)
        except AppError as e:
            messagebox.showerror("Gagal membatalkan", str(e))
            return

        messagebox.showinfo(
            "Pembatalan Berhasil",
            f"Pesanan {hasil['kode_booking']} telah dibatalkan.\n"
            f"Kursi {', '.join(hasil['kursi']) or '-'} tersedia kembali.\n"
            f"Refund simulasi: Rp {int(hasil['refund']):,}.")
        muat(state["kode"])

    # ---- Tombol (dipasang setelah fungsi tersedia) ----
    ui.tombol(baris_cari, "Cari", cari, warna=ui.WARNING, lebar=7, pady=5,
              ukuran=9).pack(side="left", padx=(0, 6))
    ui.tombol(baris_cari, "Tampilkan Semua", tampilkan_semua,
              warna=ui.ABU_TOMBOL, gaya="outline", lebar=16, pady=5,
              ukuran=9).pack(side="left")

    ui.tombol(isi_detail, "Batalkan Terpilih", batalkan, warna=ui.DANGER,
              lebar=18, pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(isi_detail, "Muat Ulang", lambda: muat(state["kode"]),
              warna=ui.ABU_TOMBOL, gaya="outline", lebar=12, pady=6,
              ukuran=9).pack(side="left")

    e_cari.bind("<Return>", cari)
    pohon.bind("<<TreeviewSelect>>", saat_pilih)

    muat()
