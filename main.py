"""
main.py
========
TITIK MASUK (entry point) aplikasi.

Cara menjalankan (PENTING di macOS):
    python3.12 main.py
Jangan pakai "python3" bawaan macOS (Tk lama -> tampilan kosong).
"""

# === SINTAKS: import ===
# import tkinter as tk -> mengambil modul tkinter (GUI bawaan Python)
# dan memberinya nama pendek 'tk' agar penulisan lebih singkat.
import tkinter as tk
import sys            # sys untuk keluar program (sys.exit)
import traceback      # traceback untuk menampilkan detail error

# Ambil kelas BioskopApp (shell + router halaman) dari file app.py.
from app import BioskopApp


def main():
    """Fungsi utama yang dijalankan saat program dieksekusi."""
    # === SINTAKS: try / except ===
    # 'try' mencoba menjalankan kode. Jika ada error, loncat ke 'except'
    # (sehingga program tidak langsung crash tanpa penjelasan).
    try:
        print("=" * 50)     # "=" * 50 -> teks "=" diulang 50 kali
        print(" Sistem Pemesanan Tiket Bioskop - CINEMA XXI")
        print("=" * 50)
        print("Menjalankan aplikasi...")

        # 1. Membuat jendela utama (root window).
        root = tk.Tk()

        # 2. Membuat objek aplikasi.
        #    Isi __init__ kelas BioskopApp menyiapkan DB & menampilkan halaman login.
        # === SINTAKS: memanggil class ===
        # BioskopApp(root) membuat OBJECT (instance) dari class BioskopApp.
        app = BioskopApp(root)

        # 3. Memaksa jendela muncul di depan (membantu di macOS).
        root.update_idletasks()                 # proses pengaturan ukuran/tata letak
        root.deiconify()                        # tampilkan jendela
        root.lift()                             # naikkan ke lapisan teratas
        root.attributes("-topmost", True)       # selalu di atas jendela lain
        root.focus_force()                      # beri fokus ke jendela ini
        # root.after(100, fungsi) = jalankan fungsi setelah 100 milidetik.
        # === SINTAKS: lambda ===
        # 'lambda: ...' adalah fungsi kecil tanpa nama (fungsi anonim).
        # Di sini dipakai untuk mematikan 'topmost' setelah 100 ms.
        root.after(100, lambda: root.attributes("-topmost", False))

        print("Aplikasi siap. Lihat jendela di layar Anda.")

        # 4. Menjalankan loop utama: jendela tetap terbuka & menunggu interaksi.
        app.run()

    except Exception:
        # Jika ada error di blok try, bagian ini yang dijalankan.
        print("ERROR: aplikasi gagal dijalankan!")
        traceback.print_exc()     # cetak detail error + lokasinya
        sys.exit(1)               # keluar program dengan kode error (1)


# === SINTAKS: if __name__ == "__main__" ===
# Baris ini memastikan main() HANYA berjalan saat file ini dieksekusi
# langsung (python3.12 main.py), BUKAN saat di-import oleh file lain.
if __name__ == "__main__":
    main()
