"""
buat_poster.py
===============
Script untuk MEMBUAT file gambar poster film (PNG) memakai library Pillow.

=== CATATAN PENTING ===
Script ini hanya dijalankan SEKALI (build-time) untuk menghasilkan file poster.
Hasilnya disimpan di data/posters/. Saat aplikasi dijalankan, program TIDAK
butuh Pillow lagi karena poster sudah berupa file .png yang dibaca tkinter.
"""

import os
import math                                        # math.cos/sin untuk gambar bintang
from PIL import Image, ImageDraw, ImageFont        # kelas-kelas dari Pillow

BASE_DIR = os.path.dirname(__file__)
POSTER_DIR = os.path.join(BASE_DIR, "data", "posters")

# Poster dibuat 2x lebih besar (tajam di layar Retina), lalu diperkecil di GUI.
LEBAR = 300
TINGGI = 420

FONT_DIR = "/System/Library/Fonts/Supplemental"    # folder font bawaan macOS
FONT_JUDUL = os.path.join(FONT_DIR, "Arial Black.ttf")
FONT_TEBAL = os.path.join(FONT_DIR, "Arial Bold.ttf")
FONT_BIASA = os.path.join(FONT_DIR, "Arial.ttf")

# === SINTAKS: dictionary (dict) ===
# Pasangan kunci -> nilai. Kunci = nama genre, nilai = tuple 3 warna (RGB).
# Format: (warna_atas, warna_bawah, warna_aksen).
SKEMA_GENRE = {
    "Action":    ((40, 10, 10),  (140, 20, 20), (255, 180, 60)),
    "Animation": ((10, 40, 80),  (30, 150, 200), (255, 230, 120)),
    "Horror":    ((8, 10, 8),    (30, 60, 30),  (150, 220, 120)),
    "Drama":     ((30, 20, 60),  (90, 50, 120), (240, 200, 255)),
    "Comedy":    ((90, 50, 10),  (230, 150, 30), (255, 255, 255)),
}
SKEMA_DEFAULT = ((20, 30, 50), (60, 90, 140), (120, 200, 255))  # jika genre tak dikenal


def _gradien(img, atas, bawah):
    """
    Mengisi latar dengan gradasi vertikal dari 'atas' ke 'bawah'.
    === LOGIKA ===
    Untuk tiap baris y (0..TINGGI-1), hitung rasio t (0 di atas, 1 di bawah),
    campur warna atas & bawah sesuai t, lalu gambar garis mendatar.
    """
    draw = ImageDraw.Draw(img)
    for y in range(TINGGI):
        t = y / (TINGGI - 1)
        r = int(atas[0] * (1 - t) + bawah[0] * t)
        g = int(atas[1] * (1 - t) + bawah[1] * t)
        b = int(atas[2] * (1 - t) + bawah[2] * t)
        draw.line([(0, y), (LEBAR, y)], fill=(r, g, b))


def _bintang(draw, cx, cy, r, isi, penuh=True):
    """
    Menggambar satu bintang (polygon).
    === LOGIKA ===
    Bintang punya 10 titik (5 ujung luar + 5 lekuk dalam) yang disusun
    memutar. Titik luar radius r, titik dalam radius r*0.45.
    === SINTAKS ===
    math.cos/sin memakai sudut radian. i*math.pi/5 menyebar tiap 36 derajat.
    """
    titik = []
    for i in range(10):
        sudut = -math.pi / 2 + i * math.pi / 5
        radius = r if i % 2 == 0 else r * 0.45      # genap=luar, ganjil=dalam
        titik.append((cx + radius * math.cos(sudut),
                      cy + radius * math.sin(sudut)))
    if penuh:
        draw.polygon(titik, fill=isi)              # bintang terisi
    else:
        draw.polygon(titik, outline=isi, width=2)  # bintang garis saja


def _bungkus_teks(draw, teks, font, lebar_maks):
    """
    Memecah teks panjang menjadi beberapa baris agar tidak melebihi lebar.
    === LOGIKA ===
    Tambah kata satu per satu; jika baris jadi terlalu lebar, mulai baris baru.
    draw.textlength(teks, font) mengukur lebar teks dalam piksel.
    """
    kata = teks.split()                            # pecah per kata
    baris, saat_ini = [], ""
    for k in kata:
        uji = (saat_ini + " " + k).strip()
        if draw.textlength(uji, font=font) <= lebar_maks:
            saat_ini = uji                         # masih muat -> lanjut
        else:
            if saat_ini:
                baris.append(saat_ini)             # simpan baris penuh
            saat_ini = k                           # mulai baris baru
    if saat_ini:
        baris.append(saat_ini)
    return baris


def buat_poster(film_id, judul, genre):
    """Membuat satu poster untuk satu film lalu menyimpannya sebagai PNG."""
    # dict.get(kunci, default) -> ambil warna genre; jika tidak ada, pakai default.
    skema = SKEMA_GENRE.get(genre, SKEMA_DEFAULT)
    warna_atas, warna_bawah, aksen = skema          # unpacking tuple

    # 1. Kanvas + gradasi
    img = Image.new("RGB", (LEBAR, TINGGI), warna_atas)
    _gradien(img, warna_atas, warna_bawah)
    draw = ImageDraw.Draw(img)

    # 2. Hiasan lingkaran (pakai lapisan RGBA transparan lalu ditempel).
    overlay = Image.new("RGBA", (LEBAR, TINGGI), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([-80, -80, 200, 200], fill=(*aksen, 40))          # (*aksen, 40) = tambah alpha
    od.ellipse([150, 260, 420, 520], fill=(255, 255, 255, 25))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    # 3. Label kecil "CINEMA XXI"
    f_kecil = ImageFont.truetype(FONT_TEBAL, 16)    # load font ukuran 16
    draw.text((20, 18), "CINEMA XXI", font=f_kecil, fill=aksen)

    # 4. Ikon film (persegi membulat + lubang-lubang).
    ikon_y = 90
    draw.rounded_rectangle([LEBAR // 2 - 45, ikon_y, LEBAR // 2 + 45, ikon_y + 66],
                           radius=10, outline=aksen, width=4)
    for i in range(3):
        ly = ikon_y + 12 + i * 18
        draw.ellipse([LEBAR // 2 - 32, ly, LEBAR // 2 - 22, ly + 10], fill=aksen)
        draw.ellipse([LEBAR // 2 + 22, ly, LEBAR // 2 + 32, ly + 10], fill=aksen)

    # 5. Judul film (dibungkus beberapa baris, rata tengah, ada bayangan).
    f_judul = ImageFont.truetype(FONT_JUDUL, 34)
    baris = _bungkus_teks(draw, judul, f_judul, LEBAR - 50)
    y = 200
    for b in baris:
        lebar_teks = draw.textlength(b, font=f_judul)
        x = (LEBAR - lebar_teks) / 2
        draw.text((x + 2, y + 2), b, font=f_judul, fill=(0, 0, 0))   # bayangan
        draw.text((x, y), b, font=f_judul, fill=(255, 255, 255))     # teks putih
        y += 42

    # 6. Genre dalam bentuk "pill" (kotak membulat).
    f_genre = ImageFont.truetype(FONT_TEBAL, 15)
    gw = draw.textlength(genre.upper(), font=f_genre)
    px, py = (LEBAR - gw) / 2, y + 14
    draw.rounded_rectangle([px - 14, py - 6, px + gw + 14, py + 24],
                           radius=14, fill=aksen)
    draw.text((px, py), genre.upper(), font=f_genre, fill=(20, 20, 20))

    # 7. Garis + bintang rating (digambar sebagai bentuk).
    draw.line([(30, TINGGI - 55), (LEBAR - 30, TINGGI - 55)], fill=aksen, width=2)
    for i in range(5):
        sx = 40 + i * 24
        _bintang(draw, sx, TINGGI - 36, 9, aksen, penuh=(i < 4))   # 4 penuh, 1 garis
    draw.text((LEBAR - 90, TINGGI - 44), "XXI", font=f_genre, fill=(255, 255, 255))

    # 8. Simpan file.
    os.makedirs(POSTER_DIR, exist_ok=True)
    path = os.path.join(POSTER_DIR, f"film_{film_id}.png")
    img.save(path)                                  # simpan sebagai PNG
    return path


def buat_poster_default():
    """Membuat poster cadangan untuk film baru yang belum punya poster."""
    img = Image.new("RGB", (LEBAR, TINGGI), (30, 41, 59))
    _gradien(img, (30, 41, 59), (51, 65, 85))
    draw = ImageDraw.Draw(img)
    f_besar = ImageFont.truetype(FONT_JUDUL, 30)
    f_kecil = ImageFont.truetype(FONT_BIASA, 15)
    draw.text((LEBAR // 2 - 60, TINGGI // 2 - 40), "[ NO", font=f_besar, fill="#7f8c8d")
    draw.text((LEBAR // 2 - 50, TINGGI // 2 - 5), "POSTER ]", font=f_besar, fill="#7f8c8d")
    draw.text((LEBAR // 2 - 55, TINGGI // 2 + 45), "CINEMA XXI", font=f_kecil, fill="#95a5a6")
    os.makedirs(POSTER_DIR, exist_ok=True)
    path = os.path.join(POSTER_DIR, "default.png")
    img.save(path)
    return path


# === SINTAKS: if __name__ == "__main__" ===
# Blok ini hanya berjalan saat file dieksekusi langsung
# (python3.12 buat_poster.py), bukan saat di-import.
if __name__ == "__main__":
    from database import init_db, get_connection
    init_db()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, judul, genre FROM film ORDER BY id")
    films = cur.fetchall()
    conn.close()

    for f in films:
        path = buat_poster(f["id"], f["judul"], f["genre"])
        print(f"Poster dibuat: {os.path.basename(path)}  <-  {f['judul']}")

    default_path = buat_poster_default()
    print(f"Poster default dibuat: {os.path.basename(default_path)}")
    print("SELESAI. Semua poster ada di folder data/posters/")
