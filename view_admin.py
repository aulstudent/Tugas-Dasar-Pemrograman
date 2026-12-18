"""
view_admin.py
=============
Halaman khusus ADMIN:
1. tampilkan_kelola_promo(app)            -> CRUD promo/diskon
2. tampilkan_laporan(app, dari, sampai)   -> ringkasan + 3 tabel statistik

=== KELOLA PROMO ===
- Form berisi: kode, tipe (persen/nominal), nilai, minimal belanja, kuota
  (kosong = tanpa batas), status aktif, dan tanggal kadaluarsa
  (kosong = tidak kadaluarsa).
- Klik baris tabel -> isi form -> "Ubah Terpilih". "Tambah Promo" membuat
  promo baru. "Hapus Terpilih" menghapus promo (riwayat transaksi tetap
  menyimpan kode promo sebagai teks).
- Validasi & aturan promo sepenuhnya di promo.py; tampilan hanya menangkap
  PromoError (turunan AppError) dan menampilkan pesannya.

=== LAPORAN ===
- Filter tanggal opsional (YYYY-MM-DD): kosong = semua periode.
- Ringkasan 5 kartu dari laporan.ringkasan_pendapatan() (hanya transaksi
  berstatus 'aktif').
- Tiga tabel dari fungsi laporan.py:
  * pendapatan_harian()  -> rekap transaksi per tanggal transaksi
  * okupansi_jadwal()    -> persentase kursi terjual per jadwal (by tgl tayang)
  * film_terpopuler(5)   -> 5 film dengan tiket terjual terbanyak
- Tabel-tabel ditaruh dalam area scroll agar muat di layar.

PIC: Shohib (promo & laporan)
"""

import tkinter as tk
from datetime import datetime
from tkinter import messagebox

import laporan
import promo
import ui
from errors import AppError


def _label_form(induk, teks, baris, kolom):
    """Label kecil untuk form grid (diletakkan di kolom genap)."""
    lbl = tk.Label(induk, text=teks, font=("Arial", 9), fg=ui.MUTED,
                   bg=ui.CARD, anchor="w")
    lbl.grid(row=baris, column=kolom, sticky="w", padx=(0, 6), pady=4)
    return lbl


# ============================ 1. KELOLA PROMO ============================

def tampilkan_kelola_promo(app):
    """Halaman admin: tambah, ubah (pilih baris), hapus promo."""
    if not app.pastikan_login(admin=True):
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "KELOLA PROMO")
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    # ---------- Form promo ----------
    form_card = ui.kartu(wadah)
    form_card.pack(fill="x", pady=(0, 12))
    form = tk.Frame(form_card, bg=ui.CARD)
    form.pack(fill="x", padx=18, pady=12)

    _label_form(form, "Kode Promo", 0, 0)
    e_kode = ui.entri(form, lebar=16)
    e_kode.grid(row=0, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Tipe", 0, 2)
    cb_tipe = ui.combo(form, ("persen", "nominal"), lebar=10)
    cb_tipe.set("persen")
    cb_tipe.grid(row=0, column=3, sticky="w", padx=(0, 18), pady=4)
    _label_form(form, "Nilai", 0, 4)
    e_nilai = ui.entri(form, lebar=12)
    e_nilai.grid(row=0, column=5, sticky="w", pady=4, ipady=3)
    tk.Label(form, text="(persen: 1-100, nominal: rupiah)",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).grid(
        row=0, column=6, sticky="w", padx=(6, 0))

    _label_form(form, "Minimal Belanja", 1, 0)
    e_minimal = ui.entri(form, lebar=12)
    e_minimal.insert(0, "0")
    e_minimal.grid(row=1, column=1, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Kuota", 1, 2)
    e_kuota = ui.entri(form, lebar=10)
    e_kuota.grid(row=1, column=3, sticky="w", padx=(0, 18), pady=4, ipady=3)
    _label_form(form, "Kadaluarsa", 1, 4)
    e_kadaluarsa = ui.entri(form, lebar=12)
    e_kadaluarsa.grid(row=1, column=5, sticky="w", pady=4, ipady=3)
    tk.Label(form, text="(YYYY-MM-DD)",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).grid(
        row=1, column=6, sticky="w", padx=(6, 0))

    _label_form(form, "Status", 2, 0)
    cb_aktif = ui.combo(form, ("Aktif", "Nonaktif"), lebar=10)
    cb_aktif.set("Aktif")
    cb_aktif.grid(row=2, column=1, sticky="w", padx=(0, 18), pady=4)
    tk.Label(form,
             text="Kuota & kadaluarsa boleh dikosongkan (tanpa batas / tidak "
                  "kadaluarsa). Kuota terpakai bertambah otomatis saat dipakai.",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).grid(
        row=2, column=2, columnspan=5, sticky="w", pady=4)

    daftar_entri = [e_kode, e_nilai, e_minimal, e_kuota, e_kadaluarsa]
    dipilih = {"id": None}
    tersimpan = {"peta": {}}

    # ---------- Tabel promo ----------
    kartu_tabel = ui.kartu(wadah)
    kartu_tabel.pack(fill="both", expand=True)
    dalam = tk.Frame(kartu_tabel, bg=ui.CARD)
    dalam.pack(fill="both", expand=True, padx=14, pady=12)
    tk.Label(dalam, text="Daftar Promo (klik baris untuk mengubah)",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w", pady=(0, 8))

    kolom = ("ID", "Kode", "Tipe", "Nilai", "Min. Belanja", "Kuota",
             "Terpakai", "Aktif", "Kadaluarsa")
    bingkai, pohon = ui.tabel(
        dalam, kolom, lebar={"ID": 40, "Kode": 110, "Tipe": 70, "Nilai": 80,
                             "Min. Belanja": 100, "Kuota": 65,
                             "Terpakai": 75, "Aktif": 75, "Kadaluarsa": 105},
        tinggi=8)
    bingkai.pack(fill="both", expand=True)

    def refresh():
        """Mengisi ulang tabel promo dari database."""
        for item in pohon.get_children():
            pohon.delete(item)
        tersimpan["peta"].clear()
        for p in promo.get_all_promos():
            tersimpan["peta"][p["id"]] = p
            nilai = (f"{p['nilai']}%" if p["tipe"] == "persen"
                     else f"Rp {int(p['nilai']):,}")
            pohon.insert(
                "", "end", iid=str(p["id"]),
                values=(p["id"], p["kode"], p["tipe"], nilai,
                        f"Rp {int(p['minimal_belanja']):,}",
                        "-" if p["kuota"] is None else p["kuota"],
                        p["terpakai"],
                        "Aktif" if p["aktif"] else "Nonaktif",
                        p["kadaluarsa"] or "-"))

    def bersihkan():
        for e in daftar_entri:
            e.delete(0, tk.END)
        e_minimal.insert(0, "0")
        cb_tipe.set("persen")
        cb_aktif.set("Aktif")
        dipilih["id"] = None
        if pohon.selection():
            pohon.selection_remove(pohon.selection())

    def saat_pilih(event=None):
        sel = pohon.selection()
        if not sel:
            return
        data = tersimpan["peta"].get(int(sel[0]))
        if data is None:
            return
        dipilih["id"] = data["id"]
        for e, nilai in zip(
                daftar_entri,
                [data["kode"], data["nilai"], data["minimal_belanja"],
                 "" if data["kuota"] is None else data["kuota"],
                 data["kadaluarsa"] or ""]):
            e.delete(0, tk.END)
            e.insert(0, str(nilai))
        cb_tipe.set(data["tipe"])
        cb_aktif.set("Aktif" if data["aktif"] else "Nonaktif")

    def ambil_form():
        """Membaca isi form menjadi parameter siap kirim ke promo.py."""
        return {
            "kode": e_kode.get(),
            "tipe": cb_tipe.get(),
            "nilai": e_nilai.get(),
            "minimal_belanja": e_minimal.get(),
            "kuota": e_kuota.get(),
            "aktif": 1 if cb_aktif.get() == "Aktif" else 0,
            "kadaluarsa": e_kadaluarsa.get(),
        }

    def tambah():
        try:
            promo.tambah_promo(**ambil_form())
        except AppError as e:
            messagebox.showerror("Gagal menambah promo", str(e))
            return
        refresh()
        bersihkan()
        messagebox.showinfo("Berhasil", "Promo berhasil ditambahkan.")

    def ubah():
        if dipilih["id"] is None:
            messagebox.showwarning("Peringatan", "Pilih promo di tabel dulu.")
            return
        try:
            promo.update_promo(dipilih["id"], **ambil_form())
        except AppError as e:
            messagebox.showerror("Gagal mengubah promo", str(e))
            return
        refresh()
        bersihkan()
        messagebox.showinfo("Berhasil", "Data promo berhasil diubah.")

    def hapus():
        sel = pohon.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih promo di tabel dulu.")
            return
        kode = pohon.item(sel[0], "values")[1]
        if not messagebox.askyesno(
                "Konfirmasi",
                f"Hapus promo '{kode}'?\nKode promo pada riwayat transaksi "
                "lama tetap tersimpan sebagai teks."):
            return
        try:
            promo.hapus_promo(int(sel[0]))
        except AppError as e:
            messagebox.showerror("Gagal menghapus promo", str(e))
            return
        refresh()
        bersihkan()

    aksi = tk.Frame(form, bg=ui.CARD)
    aksi.grid(row=3, column=0, columnspan=7, sticky="w", pady=(8, 0))
    ui.tombol(aksi, "Tambah Promo", tambah, warna=ui.SUCCESS, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Ubah Terpilih", ubah, warna=ui.WARNING, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Hapus Terpilih", hapus, warna=ui.DANGER, lebar=13,
              pady=6, ukuran=9).pack(side="left", padx=(0, 8))
    ui.tombol(aksi, "Bersihkan Form", bersihkan, warna=ui.ABU_TOMBOL,
              lebar=13, pady=6, ukuran=9).pack(side="left")

    pohon.bind("<<TreeviewSelect>>", saat_pilih)
    refresh()


# ============================ 2. LAPORAN ============================

def tampilkan_laporan(app, dari=None, sampai=None):
    """Halaman admin: ringkasan pendapatan + tabel statistik."""
    if not app.pastikan_login(admin=True):
        return

    dari = (str(dari).strip() if dari is not None else "") or None
    sampai = (str(sampai).strip() if sampai is not None else "") or None

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    if dari and sampai:
        sub = f"Periode {dari} s.d. {sampai}"
    elif dari:
        sub = f"Mulai {dari}"
    elif sampai:
        sub = f"Sampai {sampai}"
    else:
        sub = "Semua periode"
    head = ui.header(wadah, "LAPORAN & STATISTIK", sub)
    ui.tombol(head, "Kembali", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=10, pady=6, ukuran=9).pack(side="right")

    # ---------- Filter tanggal ----------
    kartu_filter = ui.kartu(wadah)
    kartu_filter.pack(fill="x", pady=(0, 8))
    baris_filter = tk.Frame(kartu_filter, bg=ui.CARD)
    baris_filter.pack(fill="x", padx=16, pady=8)

    tk.Label(baris_filter, text="Dari Tanggal:", font=("Arial", 9),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left")
    e_dari = ui.entri(baris_filter, lebar=12)
    e_dari.insert(0, dari or "")
    e_dari.pack(side="left", padx=(6, 14), ipady=3)
    tk.Label(baris_filter, text="Sampai Tanggal:", font=("Arial", 9),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left")
    e_sampai = ui.entri(baris_filter, lebar=12)
    e_sampai.insert(0, sampai or "")
    e_sampai.pack(side="left", padx=(6, 14), ipady=3)
    tk.Label(baris_filter, text="Format YYYY-MM-DD (kosongkan = semua)",
             font=("Arial", 8), fg=ui.MUTED, bg=ui.CARD).pack(side="left")

    def terapkan(event=None):
        teks_dari = e_dari.get().strip() or None
        teks_sampai = e_sampai.get().strip() or None
        for label, nilai in (("Dari tanggal", teks_dari),
                             ("Sampai tanggal", teks_sampai)):
            if nilai:
                try:
                    datetime.strptime(nilai, "%Y-%m-%d")
                except ValueError:
                    messagebox.showwarning(
                        "Format salah",
                        f"{label} harus valid dengan format YYYY-MM-DD.")
                    return
        if teks_dari and teks_sampai and teks_dari > teks_sampai:
            messagebox.showwarning(
                "Rentang salah",
                "Tanggal 'Dari' tidak boleh lebih besar dari 'Sampai'.")
            return
        app.show_laporan(teks_dari, teks_sampai)

    ui.tombol(baris_filter, "Tampilkan", terapkan, lebar=9, pady=5,
              ukuran=9).pack(side="left", padx=(8, 6))
    ui.tombol(baris_filter, "Semua Periode", lambda: app.show_laporan(),
              warna=ui.ABU_TOMBOL, gaya="outline", lebar=14, pady=5,
              ukuran=9).pack(side="left")

    # ---------- Data laporan (query agregasi) ----------
    ringkasan = laporan.ringkasan_pendapatan(dari, sampai)
    harian = laporan.pendapatan_harian(dari, sampai)
    okupansi = laporan.okupansi_jadwal(dari, sampai)
    populer = laporan.film_terpopuler(5)

    # ---------- 5 kartu ringkasan ----------
    baris_kartu = tk.Frame(wadah, bg=ui.BG)
    baris_kartu.pack(fill="x", pady=(0, 10))
    for idx, (judul, nilai, warna) in enumerate([
        ("Total Transaksi", f"{ringkasan['jumlah_transaksi']:,}", ui.PRIMARY),
        ("Tiket Terjual", f"{ringkasan['tiket_terjual']:,}", ui.PRIMARY),
        ("Pendapatan", f"Rp {ringkasan['pendapatan']:,}", ui.SUCCESS),
        ("Total Diskon", f"Rp {ringkasan['total_diskon']:,}", ui.WARNING),
        ("Total Pajak", f"Rp {ringkasan['total_pajak']:,}", ui.PRIMARY),
    ]):
        kartu = ui.kartu(baris_kartu)
        kartu.grid(row=0, column=idx, sticky="nsew", padx=4)
        baris_kartu.columnconfigure(idx, weight=1, uniform="ringkasan")
        isi = tk.Frame(kartu, bg=ui.CARD)
        isi.pack(fill="x", padx=12, pady=10)
        tk.Label(isi, text=judul, font=("Arial", 8), fg=ui.MUTED,
                 bg=ui.CARD).pack(anchor="w")
        tk.Label(isi, text=nilai, font=("Arial", 14, "bold"), fg=warna,
                 bg=ui.CARD).pack(anchor="w", pady=(2, 0))

    # ---------- 3 tabel dalam area scroll ----------
    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True)

    def kartu_tabel(judul, kolom, lebar, baris_data):
        kartu = ui.kartu(dalam)
        kartu.pack(fill="x", pady=(0, 10))
        isi = tk.Frame(kartu, bg=ui.CARD)
        isi.pack(fill="x", padx=14, pady=10)
        tk.Label(isi, text=f"{judul}  ({len(baris_data)} baris)",
                 font=("Arial", 10, "bold"), fg=ui.TEXT,
                 bg=ui.CARD).pack(anchor="w", pady=(0, 6))
        bingkai, pohon = ui.tabel(isi, kolom, lebar=lebar, tinggi=5)
        bingkai.pack(fill="x")
        for i, values in enumerate(baris_data):
            pohon.insert("", "end", iid=str(i), values=values)
        return pohon

    kartu_tabel(
        "Pendapatan Harian (berdasarkan tanggal transaksi)",
        ("Tanggal", "Transaksi", "Tiket", "Pendapatan"),
        {"Tanggal": 160, "Transaksi": 110, "Tiket": 110, "Pendapatan": 200},
        [(h["tanggal"], h["jumlah_transaksi"], h["tiket"],
          f"Rp {int(h['pendapatan']):,}") for h in harian])

    kartu_tabel(
        "Okupansi Jadwal (berdasarkan tanggal tayang)",
        ("ID", "Film", "Studio", "Tanggal", "Jam", "Terjual", "Kapasitas",
         "Okupansi"),
        {"ID": 40, "Film": 210, "Studio": 105, "Tanggal": 100, "Jam": 60,
         "Terjual": 70, "Kapasitas": 80, "Okupansi": 80},
        [(o["jadwal_id"], o["judul"], o["studio"], o["tanggal"], o["jam"],
          o["terjual"], o["total_kursi"], f"{o['persen']:.1f}%")
         for o in okupansi])

    kartu_tabel(
        "Film Terpopuler (5 teratas, transaksi aktif)",
        ("ID", "Judul", "Tiket Terjual", "Pendapatan Kotor"),
        {"ID": 55, "Judul": 320, "Tiket Terjual": 130,
         "Pendapatan Kotor": 180},
        [(f["film_id"], f["judul"], f["tiket_terjual"],
          f"Rp {int(f['pendapatan_kotor']):,}") for f in populer])

    e_sampai.bind("<Return>", terapkan)
    e_dari.bind("<Return>", terapkan)
