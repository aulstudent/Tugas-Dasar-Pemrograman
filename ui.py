"""
ui.py
=====
KOMPONEN TAMPILAN BERSAMA (dipakai semua halaman GUI).

Isi:
- Palet warna tema gelap (BG, CARD, PRIMARY, SUCCESS, DANGER, ...)
- gelapkan()       -> membuat warna hex lebih gelap
- atur_gaya_tabel()-> mengatur tema tabel ttk (Treeview) agar cocok tema gelap
- tombol()         -> tombol kustom berbasis tk.Label (bisa berwarna di macOS)
- kartu()          -> Frame kotak dengan garis tepi (card)
- header()         -> baris judul halaman + subjudul
- entri()          -> kotak input (Entry) bertema gelap
- combo()          -> dropdown (ttk.Combobox) read-only
- area_scroll()    -> area yang bisa di-scroll (kanvas + scrollbar vertikal)
- tabel()          -> Treeview + scrollbar vertikal

=== KENAPA TOMBOL MEMAKAI tk.Label, BUKAN tk.Button? ===
Di macOS (tema 'aqua'), tk.Button mengabaikan warna latar sehingga selalu
putih dan teks putihnya tidak terbaca. tk.Label menghormati bg/fg. Agar
tetap bisa diklik, Label diberi binding event:
- <Button-1> = klik kiri  -> jalankan perintah
- <Enter>    = kursor masuk -> warna hover
- <Leave>    = kursor keluar -> warna normal

PIC: Aul (komponen tampilan bersama)
"""

import tkinter as tk
from tkinter import ttk

# ---- Palet warna tema gelap ----
BG          = "#0f172a"   # latar aplikasi
CARD        = "#1e293b"   # latar kartu / panel
CARD_BORDER = "#334155"   # garis tepi kartu
PRIMARY     = "#3b82f6"   # biru (aksi utama)
SUCCESS     = "#22c55e"   # hijau (berhasil / uang / pendapatan)
DANGER      = "#ef4444"   # merah (hapus / batal / kursi terisi)
WARNING     = "#f59e0b"   # kuning (peringatan / promo)
MUTED       = "#94a3b8"   # abu-abu (teks sekunder)
TEXT        = "#f1f5f9"   # putih keabu-abuan (teks utama)
WHITE       = "#ffffff"
ABU_TOMBOL  = "#64748b"   # warna tombol netral (kembali / reset)


def gelapkan(warna_hex, faktor=0.82):
    """
    Menghasilkan warna yang lebih gelap dari warna_hex.
    Warna "#RRGGBB" dipecah menjadi R, G, B (0-255), tiap nilai dikali
    faktor (< 1 = lebih gelap), lalu digabung lagi menjadi hex.
    """
    w = warna_hex.lstrip("#")
    r = int(int(w[0:2], 16) * faktor)
    g = int(int(w[2:4], 16) * faktor)
    b = int(int(w[4:6], 16) * faktor)
    return f"#{r:02x}{g:02x}{b:02x}"


def atur_gaya_tabel():
    """Mengatur gaya ttk agar tabel (Treeview) mengikuti tema gelap."""
    gaya = ttk.Style()
    try:
        gaya.theme_use("clam")       # tema clam paling mudah diwarnai
    except tk.TclError:
        pass
    gaya.configure("Treeview",
                   background=CARD, foreground=TEXT, fieldbackground=CARD,
                   rowheight=26, font=("Arial", 10), borderwidth=0)
    gaya.configure("Treeview.Heading",
                   background=BG, foreground=PRIMARY,
                   font=("Arial", 10, "bold"), relief="flat")
    gaya.map("Treeview",
             background=[("selected", PRIMARY)],
             foreground=[("selected", WHITE)])
    # Warna dropdown (Combobox) agar menyatu dengan tema gelap.
    try:
        gaya.configure("TCombobox", fieldbackground=CARD, background=CARD,
                       foreground=TEXT, arrowcolor=TEXT)
        gaya.map("TCombobox",
                 fieldbackground=[("readonly", CARD)],
                 foreground=[("readonly", TEXT)],
                 selectbackground=[("readonly", CARD)],
                 selectforeground=[("readonly", TEXT)])
    except tk.TclError:
        pass


def tombol(induk, teks, perintah, warna=None, lebar=None, pady=7, ukuran=10,
           gaya="solid", padx=14):
    """
    Membuat tombol kustom (tk.Label) yang bisa diklik.

    gaya="solid"   -> latar warna pekat, teks putih.
    gaya="outline" -> latar kartu, garis & teks berwarna (untuk navigasi).
    `lebar` diisi jumlah karakter (opsional).
    """
    warna = warna or PRIMARY
    if gaya == "outline":
        bg, fg = CARD, warna
        border = warna
        hover_bg, hover_fg = warna, WHITE
    else:
        bg = gelapkan(warna, 0.80)
        fg = WHITE
        border = gelapkan(warna, 0.52)
        hover_bg, hover_fg = gelapkan(warna, 0.64), WHITE

    lbl = tk.Label(induk, text=teks, bg=bg, fg=fg,
                   font=("Arial", ukuran, "bold"),
                   padx=padx, pady=pady, cursor="hand2", bd=0,
                   highlightthickness=1, highlightbackground=border,
                   highlightcolor=border)
    if lebar:
        lbl.config(width=lebar)
    lbl.bind("<Enter>", lambda e: lbl.config(
        bg=hover_bg, fg=hover_fg, highlightbackground=hover_bg))
    lbl.bind("<Leave>", lambda e: lbl.config(
        bg=bg, fg=fg, highlightbackground=border))
    lbl.bind("<Button-1>", lambda e: perintah())
    return lbl


def kartu(induk, **opsi):
    """Membuat Frame berbentuk kartu (latar CARD + garis tepi)."""
    return tk.Frame(induk, bg=CARD, highlightbackground=CARD_BORDER,
                    highlightthickness=1, bd=0, **opsi)


def header(induk, judul, subjudul=None):
    """Baris judul halaman; mengembalikan Frame agar tombol bisa ditaruh kanan."""
    head = tk.Frame(induk, bg=BG)
    head.pack(fill="x", pady=(0, 12))
    tk.Label(head, text=judul, font=("Arial", 18, "bold"),
             fg=PRIMARY, bg=BG).pack(side="left")
    if subjudul:
        tk.Label(head, text=f"  -  {subjudul}", font=("Arial", 12),
                 fg=TEXT, bg=BG).pack(side="left")
    return head


def entri(induk, lebar=26, **opsi):
    """Kotak input teks bertema gelap."""
    return tk.Entry(induk, font=("Arial", 10), width=lebar, bg=BG, fg=TEXT,
                    insertbackground=PRIMARY, bd=0, highlightthickness=1,
                    highlightbackground=CARD_BORDER, highlightcolor=PRIMARY,
                    **opsi)


def combo(induk, values, lebar=18, **opsi):
    """Dropdown read-only (pengguna hanya bisa memilih dari daftar)."""
    return ttk.Combobox(induk, values=list(values), state="readonly",
                        width=lebar, font=("Arial", 10), **opsi)


def area_scroll(induk):
    """
    Membuat area yang dapat digulir (scroll) vertikal.

    Mengembalikan (kontainer, dalam):
    - kontainer : Frame yang di-pack ke halaman (fill both, expand).
    - dalam     : Frame tempat menaruh isi; tingginya mengikuti isi.
    Kanvas menampilkan `dalam`; scrollbar menggeser kanvas. Event MouseWheel
    di-bind hanya saat kursor berada di area ini (bind_all/unbind_all).
    """
    kontainer = tk.Frame(induk, bg=BG)
    kanvas = tk.Canvas(kontainer, bg=BG, highlightthickness=0)
    gulir = ttk.Scrollbar(kontainer, orient="vertical", command=kanvas.yview)
    dalam = tk.Frame(kanvas, bg=BG)

    jendela = kanvas.create_window((0, 0), window=dalam, anchor="nw")
    # Saat ukuran isi berubah -> perbarui area scroll.
    dalam.bind("<Configure>", lambda e: kanvas.configure(
        scrollregion=kanvas.bbox("all")))
    # Saat ukuran kanvas berubah -> lebar isi mengikuti lebar kanvas.
    kanvas.bind("<Configure>", lambda e: kanvas.itemconfig(jendela, width=e.width))
    kanvas.configure(yscrollcommand=gulir.set)
    kanvas.pack(side="left", fill="both", expand=True)
    gulir.pack(side="right", fill="y")

    def _roda_mouse(event):
        # event.delta > 0 berarti roda digulir ke atas -> -1 unit.
        arah = -1 if event.delta > 0 else 1
        kanvas.yview_scroll(arah, "units")

    kanvas.bind("<Enter>", lambda e: kanvas.bind_all("<MouseWheel>", _roda_mouse))
    kanvas.bind("<Leave>", lambda e: kanvas.unbind_all("<MouseWheel>"))
    return kontainer, dalam


def tabel(induk, kolom, lebar=None, tinggi=8):
    """
    Membuat Treeview (tabel) + scrollbar vertikal.

    kolom  : tuple nama kolom, contoh ("ID", "Judul").
    lebar  : dict lebar kolom, contoh {"ID": 50, "Judul": 260}.
    tinggi : jumlah baris yang terlihat.
    Mengembalikan (bingkai, pohon). `bingkai` di-pack oleh pemanggil.
    """
    bingkai = tk.Frame(induk, bg=CARD)
    pohon = ttk.Treeview(bingkai, columns=kolom, show="headings", height=tinggi)
    for k in kolom:
        pohon.heading(k, text=k)
        w = (lebar or {}).get(k, 100)
        rata = "w" if k in ("Judul", "Film", "Pemesan") else "center"
        pohon.column(k, width=w, anchor=rata, minwidth=40, stretch=True)
    gulir = ttk.Scrollbar(bingkai, orient="vertical", command=pohon.yview)
    pohon.configure(yscrollcommand=gulir.set)
    pohon.pack(side="left", fill="both", expand=True)
    gulir.pack(side="right", fill="y")
    return bingkai, pohon
