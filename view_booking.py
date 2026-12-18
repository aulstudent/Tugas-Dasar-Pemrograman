"""
view_booking.py
===============
Tampilan ALUR PEMESANAN TIKET:
1. tampilkan_pilih_kursi(app, jadwal_id)  -> peta kursi (klik untuk memilih)
2. tampilkan_checkout(app, jadwal_id, daftar_kursi) -> rincian biaya + promo
                                                        + metode bayar
3. tampilkan_struk(app, pemesanan)        -> bukti pembayaran + simpan .txt

Konsep tampilan:
- Peta kursi dibuat dengan `grid()`: baris = huruf (A, B, ...), kolom = angka.
  Warna kursi:
    hijau gelap = tersedia, biru = dipilih, merah gelap = sudah dipesan.
  Kursi yang sudah dipesan TIDAK punya binding klik (tidak bisa dipilih).
- `terpilih` adalah himpunan (set) nomor kursi; `label_kursi` menyimpan Label
  tiap kursi agar warnanya bisa diperbarui tanpa membangun ulang halaman.
- Checkout menghitung ringkasan lewat `tiket.hitung_ringkasan()` (subtotal,
  diskon promo, PPN 10%, total). Promo diterapkan/dihapus dengan tombol.
- Saat "Konfirmasi & Bayar" ditekan, `tiket.buat_pemesanan()` yang menyimpan
  secara atomik; jika gagal (mis. kursi keburu dipesan) pesan error tampil.
- Struk bisa disimpan ke file teks (.txt) lewat tkinter.filedialog.

PIC: Ilham (pilih kursi, checkout, struk)
"""

import tkinter as tk
from tkinter import filedialog, messagebox

import jadwal
import tiket
import ui
from errors import AppError

# ---- Warna khusus peta kursi (diturunkan dari palet tema gelap) ----
_WARNA_TERSEDIA = ui.gelapkan(ui.SUCCESS, 0.32)
_WARNA_TERSEDIA_HOVER = ui.gelapkan(ui.SUCCESS, 0.50)
_WARNA_DIPESAN = ui.gelapkan(ui.DANGER, 0.28)


def _rupiah(nilai):
    """Format angka menjadi 'Rp 50,000' (pemisah ribuan koma)."""
    return f"Rp {int(nilai):,}"


# ============================ 1. PILIH KURSI ============================

def tampilkan_pilih_kursi(app, jadwal_id):
    """Halaman peta kursi untuk satu jadwal tayang."""
    if not app.pastikan_login():
        return

    j = jadwal.get_jadwal_by_id(jadwal_id)
    if j is None:
        messagebox.showerror("Error", "Jadwal tidak ditemukan.")
        app.show_dashboard()
        return

    daftar = tiket.get_kursi(jadwal_id)
    if not daftar:
        messagebox.showerror("Error", "Jadwal ini belum memiliki data kursi.")
        app.show_jadwal(j["film_id"])
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "PILIH KURSI", j["judul"])
    ui.tombol(head, "Kembali", lambda: app.show_jadwal(j["film_id"]),
              warna=ui.ABU_TOMBOL, lebar=10, pady=6,
              ukuran=9).pack(side="right")

    # ---- Kartu info jadwal ----
    info = ui.kartu(wadah)
    info.pack(fill="x", pady=(0, 8))
    isi_info = tk.Frame(info, bg=ui.CARD)
    isi_info.pack(fill="x", padx=16, pady=10)
    tk.Label(isi_info,
             text=f"{j['studio']}  •  {j['tanggal']}  •  {j['jam']}  •  "
                  f"{_rupiah(j['harga'])} / tiket",
             font=("Arial", 11, "bold"), fg=ui.TEXT,
             bg=ui.CARD).pack(anchor="w")
    tk.Label(isi_info,
             text=f"Sisa {j['sisa_kursi']} dari {j['total_kursi']} kursi. "
                  "Klik kursi hijau untuk memilih/membatalkan pilihan.",
             font=("Arial", 9), fg=ui.MUTED, bg=ui.CARD).pack(anchor="w",
                                                               pady=(2, 0))

    _legenda_kursi(wadah)

    # ---- Peta kursi dalam area scroll ----
    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True, pady=(4, 0))

    papan_luar = ui.kartu(dalam)
    papan_luar.pack(padx=8, pady=8)
    papan = tk.Frame(papan_luar, bg=ui.CARD)
    papan.pack(padx=18, pady=14)

    tk.Label(papan, text="L A Y A R", font=("Arial", 9, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).grid(
        row=0, column=0, columnspan=max(1, j["kolom"]), sticky="we",
        pady=(0, 12))

    status = {k["nomor_kursi"]: k["status"] for k in daftar}
    urutan = [k["nomor_kursi"] for k in daftar]
    terpilih = set()
    label_kursi = {}

    def warna_kursi(nomor, hover=False):
        """Menentukan (warna_latar, warna_teks) sebuah kursi."""
        if status.get(nomor) != "tersedia":
            return _WARNA_DIPESAN, ui.MUTED
        if nomor in terpilih:
            latar = ui.gelapkan(ui.PRIMARY, 0.84) if hover else ui.PRIMARY
            return latar, ui.WHITE
        latar = _WARNA_TERSEDIA_HOVER if hover else _WARNA_TERSEDIA
        return latar, ui.WHITE

    def perbarui():
        """Mewarnai ulang semua kursi + memperbarui total sementara."""
        for nomor, lbl in label_kursi.items():
            latar, teks = warna_kursi(nomor)
            lbl.configure(bg=latar, fg=teks, highlightbackground=latar)
        lbl_total.config(
            text=f"Total sementara ({len(terpilih)} kursi): "
                 f"{_rupiah(len(terpilih) * j['harga'])}")

    def hover(nomor, masuk):
        if status.get(nomor) != "tersedia":
            return
        latar, teks = warna_kursi(nomor, hover=masuk)
        label_kursi[nomor].configure(bg=latar, fg=teks,
                                     highlightbackground=latar)

    def klik(nomor):
        if status.get(nomor) != "tersedia":
            return
        if nomor in terpilih:
            terpilih.remove(nomor)
        else:
            terpilih.add(nomor)
        perbarui()

    # Membuat Label untuk setiap kursi sesuai ukuran studio (baris x kolom).
    for i in range(j["baris"]):
        for c in range(1, j["kolom"] + 1):
            nomor = f"{chr(65 + i)}{c}"
            tersedia = status.get(nomor) == "tersedia"
            lbl = tk.Label(papan, text=nomor, font=("Arial", 8, "bold"),
                           width=3, padx=3, pady=6, bd=0, highlightthickness=1,
                           cursor="hand2" if tersedia else "arrow")
            lbl.grid(row=i + 1, column=c - 1, padx=2, pady=2)
            label_kursi[nomor] = lbl
            if tersedia:
                lbl.bind("<Button-1>", lambda e, n=nomor: klik(n))
                lbl.bind("<Enter>", lambda e, n=nomor: hover(n, True))
                lbl.bind("<Leave>", lambda e, n=nomor: hover(n, False))

    # ---- Bar bawah: total sementara + tombol lanjut ----
    bawah = ui.kartu(wadah)
    bawah.pack(fill="x", pady=(8, 0))
    baris_bawah = tk.Frame(bawah, bg=ui.CARD)
    baris_bawah.pack(fill="x", padx=16, pady=10)

    lbl_total = tk.Label(baris_bawah, text="", font=("Arial", 13, "bold"),
                         fg=ui.SUCCESS, bg=ui.CARD)
    lbl_total.pack(side="left")

    def lanjut():
        if not terpilih:
            messagebox.showwarning("Peringatan",
                                   "Pilih minimal satu kursi terlebih dahulu.")
            return
        # Urutkan sesuai urutan kursi di database (A1, A2, ..., B1, ...).
        dipilih_urut = [k for k in urutan if k in terpilih]
        app.show_checkout(jadwal_id, dipilih_urut)

    ui.tombol(baris_bawah, "Lanjut ke Pembayaran", lanjut, warna=ui.SUCCESS,
              lebar=20, pady=8, ukuran=10).pack(side="right")

    perbarui()


def _legenda_kursi(induk):
    """Keterangan warna kursi (tersedia / dipilih / sudah dipesan)."""
    baris = tk.Frame(induk, bg=ui.BG)
    baris.pack(fill="x", pady=(0, 2))
    for teks, warna in [("Tersedia", _WARNA_TERSEDIA),
                        ("Dipilih", ui.PRIMARY),
                        ("Sudah dipesan", _WARNA_DIPESAN)]:
        item = tk.Frame(baris, bg=ui.BG)
        item.pack(side="left", padx=(0, 18))
        tk.Label(item, text="   ", bg=warna, highlightthickness=1,
                 highlightbackground=ui.CARD_BORDER).pack(side="left",
                                                         padx=(0, 5))
        tk.Label(item, text=teks, font=("Arial", 9), fg=ui.MUTED,
                 bg=ui.BG).pack(side="left")


# ============================ 2. CHECKOUT ============================

def _baris_rincian(induk, label, nilai="", tebal=False, warna_nilai=None):
    """Membuat satu baris 'label kiri - nilai kanan'; mengembalikan Label nilai."""
    baris = tk.Frame(induk, bg=ui.CARD)
    baris.pack(fill="x", pady=2)
    tk.Label(baris, text=label, font=("Arial", 10, "bold" if tebal else "normal"),
             fg=ui.TEXT if tebal else ui.MUTED, bg=ui.CARD).pack(side="left")
    lbl = tk.Label(baris, text=nilai,
                   font=("Arial", 11 if tebal else 10,
                         "bold" if tebal else "normal"),
                   fg=warna_nilai or ui.TEXT, bg=ui.CARD)
    lbl.pack(side="right")
    return lbl


def tampilkan_checkout(app, jadwal_id, daftar_kursi):
    """Halaman checkout: rincian biaya, promo, metode bayar, konfirmasi."""
    if not app.pastikan_login():
        return

    daftar_kursi = [str(k).strip().upper() for k in (daftar_kursi or [])
                    if str(k).strip()]
    if not daftar_kursi:
        messagebox.showwarning("Peringatan", "Pilih kursi terlebih dahulu.")
        app.show_kursi(jadwal_id)
        return

    j = jadwal.get_jadwal_by_id(jadwal_id)
    if j is None:
        messagebox.showerror("Error", "Jadwal tidak ditemukan.")
        app.show_dashboard()
        return

    # Pastikan kursi yang dibawa dari halaman pilih kursi masih tersedia.
    peta = {k["nomor_kursi"]: k["status"] for k in tiket.get_kursi(jadwal_id)}
    tidak_tersedia = [k for k in daftar_kursi if peta.get(k) != "tersedia"]
    if tidak_tersedia:
        messagebox.showerror(
            "Kursi tidak tersedia",
            "Kursi berikut sudah dipesan: " + ", ".join(tidak_tersedia) +
            ". Silakan pilih kursi lain.")
        app.show_kursi(jadwal_id)
        return

    jumlah = len(daftar_kursi)
    app.clear()

    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "CHECKOUT", f"{j['judul']} - {jumlah} tiket")
    ui.tombol(head, "Kembali Pilih Kursi",
              lambda: app.show_kursi(jadwal_id), warna=ui.ABU_TOMBOL,
              lebar=18, pady=6, ukuran=9).pack(side="right")

    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True)

    # ---------- Kartu rincian pesanan ----------
    kartu_rincian = ui.kartu(dalam)
    kartu_rincian.pack(fill="x", pady=(0, 10))
    isi_rincian = tk.Frame(kartu_rincian, bg=ui.CARD)
    isi_rincian.pack(fill="x", padx=18, pady=12)
    tk.Label(isi_rincian, text="RINCIAN PESANAN", font=("Arial", 11, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).pack(anchor="w", pady=(0, 6))

    _baris_rincian(isi_rincian, "Film", j["judul"])
    _baris_rincian(isi_rincian, "Studio", j["studio"])
    _baris_rincian(isi_rincian, "Jadwal Tayang", f"{j['tanggal']} pukul {j['jam']}")
    _baris_rincian(isi_rincian, "Kursi", ", ".join(daftar_kursi))
    _baris_rincian(isi_rincian, "Jumlah Tiket",
                   f"{jumlah} x {_rupiah(j['harga'])}")

    tk.Frame(isi_rincian, bg=ui.CARD_BORDER, height=1).pack(fill="x",
                                                           pady=(8, 6))
    lbl_subtotal = _baris_rincian(isi_rincian, "Subtotal")
    lbl_diskon = _baris_rincian(isi_rincian, "Diskon")
    lbl_pajak = _baris_rincian(isi_rincian, "PPN 10%")
    lbl_total = _baris_rincian(isi_rincian, "Total Bayar", tebal=True,
                               warna_nilai=ui.SUCCESS)

    # ---------- Kartu pembayaran ----------
    kartu_bayar = ui.kartu(dalam)
    kartu_bayar.pack(fill="x")
    isi_bayar = tk.Frame(kartu_bayar, bg=ui.CARD)
    isi_bayar.pack(fill="x", padx=18, pady=12)
    tk.Label(isi_bayar, text="PROMO & PEMBAYARAN", font=("Arial", 11, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).pack(anchor="w", pady=(0, 6))

    # Bagian promo (Entry + tombol dibuat setelah fungsi didefinisikan).
    tk.Label(isi_bayar, text="Kode Promo (opsional)", font=("Arial", 9),
             fg=ui.MUTED, bg=ui.CARD).pack(anchor="w")
    baris_promo = tk.Frame(isi_bayar, bg=ui.CARD)
    baris_promo.pack(fill="x", pady=(4, 0))
    e_promo = ui.entri(baris_promo, lebar=22)
    e_promo.pack(side="left", ipady=4)

    lbl_promo = tk.Label(isi_bayar, text="Belum ada promo diterapkan.",
                         font=("Arial", 9), fg=ui.MUTED, bg=ui.CARD,
                         anchor="w", justify="left", wraplength=640)
    lbl_promo.pack(fill="x", pady=(4, 0))

    # Bagian metode pembayaran (Combobox read-only).
    bagian_metode = tk.Frame(isi_bayar, bg=ui.CARD)
    bagian_metode.pack(fill="x", pady=(12, 0))
    tk.Label(bagian_metode, text="Metode Pembayaran", font=("Arial", 9),
             fg=ui.MUTED, bg=ui.CARD).pack(anchor="w")
    cb_metode = ui.combo(bagian_metode, tiket.METODE_BAYAR, lebar=16)
    cb_metode.set("Tunai")
    cb_metode.pack(anchor="w", pady=(4, 0), ipady=2)
    tk.Label(bagian_metode,
             text="Tunai: masukkan uang diterima (boleh lebih, ada kembalian). "
                  "QRIS/Debit: simulasi bayar pas.",
             font=("Arial", 8), fg=ui.MUTED,
             bg=ui.CARD).pack(anchor="w", pady=(4, 0))

    # Bagian uang tunai (ditampilkan hanya bila metode = Tunai).
    bagian_uang = tk.Frame(isi_bayar, bg=ui.CARD)
    bagian_uang.pack(fill="x", pady=(10, 0))
    frame_tunai = tk.Frame(bagian_uang, bg=ui.CARD)
    baris_uang = tk.Frame(frame_tunai, bg=ui.CARD)
    baris_uang.pack(fill="x")
    tk.Label(baris_uang, text="Uang Diterima (Rp)", font=("Arial", 9),
             fg=ui.MUTED, bg=ui.CARD).pack(side="left", padx=(0, 8))
    e_uang = ui.entri(baris_uang, lebar=16)
    e_uang.pack(side="left", ipady=4)
    lbl_kembalian = tk.Label(frame_tunai, text="", font=("Arial", 10, "bold"),
                             fg=ui.MUTED, bg=ui.CARD, anchor="w",
                             justify="left", wraplength=640)
    lbl_kembalian.pack(fill="x", pady=(4, 0))

    info_nontunai = tk.Label(bagian_uang, text="", font=("Arial", 10, "bold"),
                             fg=ui.MUTED, bg=ui.CARD, anchor="w",
                             justify="left", wraplength=640)

    # State: promo yang sedang diterapkan + ringkasan biaya terkini.
    promo_aktif = {"kode": None}
    ringkasan_terkini = {"data": tiket.hitung_ringkasan(j["harga"], jumlah)}

    def perbarui_kembalian():
        """Menghitung ulang info kembalian / info non-tunai dari total terkini."""
        total = ringkasan_terkini["data"]["total"]
        if cb_metode.get() == "Tunai":
            teks = e_uang.get().strip()
            if teks == "":
                lbl_kembalian.config(
                    text="Masukkan nominal uang tunai yang diterima.",
                    fg=ui.MUTED)
                return
            try:
                uang = int(teks)
            except ValueError:
                lbl_kembalian.config(
                    text="Nominal uang harus berupa angka bulat (tanpa titik/koma).",
                    fg=ui.DANGER)
                return
            if uang < total:
                lbl_kembalian.config(
                    text=f"Uang kurang {_rupiah(total - uang)}.",
                    fg=ui.DANGER)
            else:
                lbl_kembalian.config(
                    text=f"Kembalian: {_rupiah(uang - total)}", fg=ui.SUCCESS)
        else:
            info_nontunai.config(
                text=f"Pembayaran {cb_metode.get()} (simulasi): dianggap bayar pas "
                     f"{_rupiah(total)}, kembalian Rp 0.")

    def perbarui_ringkasan():
        """Menghitung ulang subtotal/diskon/PPN/total dan memperbarui label."""
        try:
            data = tiket.hitung_ringkasan(j["harga"], jumlah,
                                          promo_aktif["kode"])
        except AppError as e:
            # Promo tidak valid lagi -> lepas promonya.
            promo_aktif["kode"] = None
            data = tiket.hitung_ringkasan(j["harga"], jumlah)
            lbl_promo.config(text=str(e), fg=ui.DANGER)
        ringkasan_terkini["data"] = data

        lbl_subtotal.config(text=_rupiah(data["subtotal"]))
        lbl_diskon.config(
            text=("- " if data["diskon"] else "") + _rupiah(data["diskon"]),
            fg=ui.WARNING if data["diskon"] else ui.TEXT)
        lbl_pajak.config(text=_rupiah(data["pajak"]))
        lbl_total.config(text=_rupiah(data["total"]))
        perbarui_kembalian()

    def terapkan_promo(event=None):
        kode = e_promo.get().strip().upper()
        if not kode:
            messagebox.showwarning("Peringatan",
                                   "Masukkan kode promo terlebih dahulu.")
            e_promo.focus_set()
            return
        try:
            data = tiket.hitung_ringkasan(j["harga"], jumlah, kode)
        except AppError as e:
            promo_aktif["kode"] = None
            lbl_promo.config(text=f"Promo gagal: {e}", fg=ui.DANGER)
            perbarui_ringkasan()
            return
        promo_aktif["kode"] = data["promo"]["kode"]
        e_promo.delete(0, tk.END)
        e_promo.insert(0, data["promo"]["kode"])
        lbl_promo.config(
            text=f"Promo {data['promo']['kode']} diterapkan. "
                 f"Hemat {_rupiah(data['diskon'])}.",
            fg=ui.SUCCESS)
        perbarui_ringkasan()

    def hapus_promo():
        promo_aktif["kode"] = None
        e_promo.delete(0, tk.END)
        lbl_promo.config(text="Belum ada promo diterapkan.", fg=ui.MUTED)
        perbarui_ringkasan()

    def saat_ubah_promo(event=None):
        # Jika pengguna mengetik ulang kode setelah promo diterapkan, lepas
        # promo lama agar total kembali normal sampai "Terapkan" ditekan lagi.
        if promo_aktif["kode"] is not None and \
                e_promo.get().strip().upper() != promo_aktif["kode"]:
            promo_aktif["kode"] = None
            lbl_promo.config(
                text="Kode promo berubah. Klik 'Terapkan' untuk menghitung ulang.",
                fg=ui.MUTED)
            perbarui_ringkasan()

    def ganti_metode(event=None):
        frame_tunai.pack_forget()
        info_nontunai.pack_forget()
        if cb_metode.get() == "Tunai":
            frame_tunai.pack(fill="x")
        else:
            info_nontunai.pack(fill="x")
        perbarui_kembalian()

    def konfirmasi():
        metode = cb_metode.get().strip()
        if metode not in tiket.METODE_BAYAR:
            messagebox.showwarning("Peringatan", "Pilih metode pembayaran.")
            return
        data = ringkasan_terkini["data"]
        uang = None
        if metode == "Tunai":
            teks = e_uang.get().strip()
            if teks == "":
                messagebox.showwarning("Peringatan",
                                       "Nominal uang tunai wajib diisi.")
                e_uang.focus_set()
                return
            try:
                uang = int(teks)
            except ValueError:
                messagebox.showwarning(
                    "Peringatan",
                    "Nominal uang harus berupa angka bulat (tanpa titik/koma).")
                e_uang.focus_set()
                return
            if uang < data["total"]:
                messagebox.showwarning(
                    "Peringatan",
                    f"Uang kurang {_rupiah(data['total'] - uang)}.")
                e_uang.focus_set()
                return

        if not messagebox.askyesno(
                "Konfirmasi Pembayaran",
                f"Total bayar {_rupiah(data['total'])} dengan {metode}.\n"
                "Lanjutkan pemesanan?"):
            return

        try:
            pesanan = tiket.buat_pemesanan(
                app.user["id"], jadwal_id, daftar_kursi,
                kode_promo=promo_aktif["kode"], metode_bayar=metode,
                uang_bayar=uang)
        except AppError as e:
            messagebox.showerror("Pemesanan gagal", str(e))
            return
        app.show_struk(pesanan)

    # ---- Tombol-tombol (dipasang setelah fungsinya siap) ----
    ui.tombol(baris_promo, "Terapkan", terapkan_promo, warna=ui.WARNING,
              lebar=10, pady=5, ukuran=9).pack(side="left", padx=(8, 0))
    ui.tombol(baris_promo, "Hapus", hapus_promo, warna=ui.ABU_TOMBOL,
              gaya="outline", lebar=8, pady=5, ukuran=9).pack(
        side="left", padx=(6, 0))

    baris_tombol = tk.Frame(isi_bayar, bg=ui.CARD)
    baris_tombol.pack(fill="x", pady=(14, 0))
    ui.tombol(baris_tombol, "Konfirmasi & Bayar", konfirmasi,
              warna=ui.SUCCESS, lebar=20, pady=8, ukuran=10).pack(side="left")
    ui.tombol(baris_tombol, "Batal", lambda: app.show_kursi(jadwal_id),
              warna=ui.ABU_TOMBOL, gaya="outline", lebar=12, pady=8,
              ukuran=10).pack(side="left", padx=(8, 0))

    # Event binding.
    e_promo.bind("<KeyRelease>", saat_ubah_promo)
    e_promo.bind("<Return>", terapkan_promo)
    cb_metode.bind("<<ComboboxSelected>>", ganti_metode)
    e_uang.bind("<KeyRelease>", lambda e: perbarui_kembalian())
    e_uang.bind("<Return>", lambda e: konfirmasi())

    perbarui_ringkasan()
    ganti_metode()


# ============================ 3. STRUK ============================

def _daftar_kursi_data(data):
    """Mengambil daftar kursi dari dict pemesanan (list atau teks dipisah koma)."""
    kursi = data.get("daftar_kursi")
    if kursi is None:
        kursi = data.get("kursi", [])
    if isinstance(kursi, str):
        kursi = [k.strip() for k in kursi.split(",") if k.strip()]
    return [str(k) for k in (kursi or [])]


def teks_struk(data):
    """Menyusun isi struk dalam bentuk teks (dipakai untuk tampilan & simpan .txt)."""
    kursi = ", ".join(_daftar_kursi_data(data)) or "-"
    promo = data.get("kode_promo") or "-"
    garis = "=" * 56
    tipis = "-" * 56
    baris = [
        garis,
        "             CINEMA XXI - STRUK PEMESANAN",
        garis,
        f"Kode Booking   : {data.get('kode_booking', '-')}",
        f"Status         : {str(data.get('status', '-')).upper()}",
        f"Waktu Pesan    : {data.get('tanggal_pesan', '-')}",
        tipis,
        f"Film           : {data.get('judul', '-')}",
        f"Studio         : {data.get('studio', '-')}",
        f"Jadwal Tayang  : {data.get('tanggal', '-')} pukul "
        f"{data.get('jam', '-')}",
        f"Kursi          : {kursi}",
        f"Jumlah Tiket   : {data.get('jumlah_tiket', len(_daftar_kursi_data(data)))}",
        f"Metode Bayar   : {data.get('metode_bayar', '-')}",
        tipis,
        f"Subtotal       : {_rupiah(data.get('subtotal', 0))}",
        f"Diskon ({promo}) : - {_rupiah(data.get('diskon', 0))}",
        f"PPN 10%        : {_rupiah(data.get('pajak', 0))}",
        f"Total Bayar    : {_rupiah(data.get('total_bayar', 0))}",
        f"Uang Bayar     : {_rupiah(data.get('uang_bayar', 0))}",
        f"Kembalian      : {_rupiah(data.get('kembalian', 0))}",
        garis,
        "Terima kasih telah memesan di CINEMA XXI.",
        "Tunjukkan kode booking ini saat memasuki studio.",
    ]
    return "\n".join(baris) + "\n"


def tampilkan_struk(app, pemesanan):
    """Halaman bukti pembayaran + tombol simpan struk (.txt)."""
    if not app.pastikan_login():
        return

    data = pemesanan
    if isinstance(data, int):
        data = tiket.get_pemesanan_by_id(data)
    elif isinstance(data, dict) and "judul" not in data and data.get("id"):
        # Dict parsial (mis. hanya hasil query riwayat) -> ambil data lengkap.
        data = tiket.get_pemesanan_by_id(data["id"])
    if not data:
        messagebox.showerror("Error", "Data pemesanan tidak ditemukan.")
        app.show_dashboard()
        return

    app.clear()
    wadah = tk.Frame(app.root, bg=ui.BG)
    wadah.pack(fill="both", expand=True, padx=24, pady=16)

    head = ui.header(wadah, "PEMBAYARAN BERHASIL",
                     f"Kode Booking {data.get('kode_booking', '-')}")
    ui.tombol(head, "Ke Dashboard", app.show_dashboard, warna=ui.ABU_TOMBOL,
              lebar=14, pady=6, ukuran=9).pack(side="right")

    kontainer, dalam = ui.area_scroll(wadah)
    kontainer.pack(fill="both", expand=True)

    kartu = ui.kartu(dalam)
    kartu.pack(fill="x", pady=(0, 10))
    isi = tk.Frame(kartu, bg=ui.CARD)
    isi.pack(fill="x", padx=20, pady=14)

    tk.Label(isi, text="CINEMA XXI", font=("Arial", 16, "bold"),
             fg=ui.PRIMARY, bg=ui.CARD).pack(anchor="w")
    tk.Label(isi, text="STRUK PEMESANAN TIKET", font=("Arial", 10, "bold"),
             fg=ui.MUTED, bg=ui.CARD).pack(anchor="w", pady=(0, 10))

    status = str(data.get("status", "-")).upper()
    lbl_kode = tk.Label(isi, text=data.get("kode_booking", "-"),
                        font=("Arial", 17, "bold"),
                        fg=ui.SUCCESS if status == "AKTIF" else ui.DANGER,
                        bg=ui.CARD)
    lbl_kode.pack(anchor="w")

    def baris(label, nilai, tebal=False, warna=None):
        b = tk.Frame(isi, bg=ui.CARD)
        b.pack(fill="x", pady=2)
        tk.Label(b, text=label, font=("Arial", 10, "bold" if tebal else "normal"),
                 fg=ui.TEXT if tebal else ui.MUTED, bg=ui.CARD).pack(side="left")
        tk.Label(b, text=nilai,
                 font=("Arial", 11 if tebal else 10,
                       "bold" if tebal else "normal"),
                 fg=warna or ui.TEXT, bg=ui.CARD).pack(side="right")

    tk.Frame(isi, bg=ui.CARD_BORDER, height=1).pack(fill="x", pady=8)
    baris("Status", status, warna=ui.SUCCESS if status == "AKTIF" else ui.DANGER)
    baris("Waktu Pesan", data.get("tanggal_pesan", "-"))
    baris("Film", data.get("judul", "-"))
    baris("Studio", data.get("studio", "-"))
    baris("Jadwal Tayang",
          f"{data.get('tanggal', '-')} pukul {data.get('jam', '-')}")
    baris("Kursi", ", ".join(_daftar_kursi_data(data)) or "-")
    baris("Jumlah Tiket", str(data.get("jumlah_tiket", len(_daftar_kursi_data(data)))))
    baris("Metode Bayar", data.get("metode_bayar", "-"))

    tk.Frame(isi, bg=ui.CARD_BORDER, height=1).pack(fill="x", pady=8)
    baris("Subtotal", _rupiah(data.get("subtotal", 0)))
    baris(f"Diskon ({data.get('kode_promo') or '-'})",
          "- " + _rupiah(data.get("diskon", 0)))
    baris("PPN 10%", _rupiah(data.get("pajak", 0)))
    baris("Total Bayar", _rupiah(data.get("total_bayar", 0)), tebal=True,
          warna=ui.SUCCESS)
    baris("Uang Bayar", _rupiah(data.get("uang_bayar", 0)))
    baris("Kembalian", _rupiah(data.get("kembalian", 0)))

    tk.Frame(isi, bg=ui.CARD_BORDER, height=1).pack(fill="x", pady=8)
    tk.Label(isi, text="Terima kasih telah memesan di CINEMA XXI.\n"
                       "Tunjukkan kode booking ini saat memasuki studio.",
             font=("Arial", 9), fg=ui.MUTED, bg=ui.CARD,
             justify="left").pack(anchor="w")

    # ---- Tombol aksi ----
    baris_tombol = tk.Frame(dalam, bg=ui.BG)
    baris_tombol.pack(fill="x", pady=(0, 6))

    def simpan():
        teks = teks_struk(data)
        nama_bawaan = f"struk_{data.get('kode_booking', 'pemesanan')}.txt"
        path = filedialog.asksaveasfilename(
            parent=app.root, title="Simpan Struk",
            defaultextension=".txt", initialfile=nama_bawaan,
            filetypes=[("File teks", "*.txt"), ("Semua file", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(teks)
        except OSError as e:
            messagebox.showerror("Gagal menyimpan", f"Struk gagal disimpan: {e}")
            return
        messagebox.showinfo("Berhasil", f"Struk disimpan ke:\n{path}")

    ui.tombol(baris_tombol, "Simpan Struk (.txt)", simpan, warna=ui.SUCCESS,
              lebar=20, pady=8, ukuran=10).pack(side="left")
    ui.tombol(baris_tombol, "Lihat Riwayat", app.show_riwayat, warna=ui.PRIMARY,
              lebar=15, pady=8, ukuran=10).pack(side="left", padx=(8, 0))
    ui.tombol(baris_tombol, "Pesan Tiket Lain", app.show_dashboard,
              warna=ui.ABU_TOMBOL, gaya="outline", lebar=16, pady=8,
              ukuran=10).pack(side="left", padx=(8, 0))
