"""
errors.py
=========
Kumpulan kelas ERROR KHUSUS aplikasi.

Kenapa perlu file ini?
- Semua error buatan kita mewarisi AppError (turunan ValueError), sehingga
  tampilan (GUI) cukup menangkap satu jenis error: `except AppError as e`.
- Pesan error ditulis dalam bahasa Indonesia dan aman ditampilkan ke pengguna
  (tidak membocorkan detail SQL).

Konsep: INHERITANCE (pewarisan). AuthError mewarisi AppError, jadi AuthError
otomatis dianggap AppError juga.
"""


class AppError(ValueError):
    """Kesalahan umum aplikasi (validasi / aturan bisnis)."""


class AuthError(AppError):
    """Kesalahan saat registrasi / login."""


class FilmError(AppError):
    """Kesalahan saat mengelola data film."""


class JadwalError(AppError):
    """Kesalahan saat mengelola studio / jadwal tayang."""


class PromoError(AppError):
    """Kesalahan saat validasi / pengelolaan promo."""


class BookingError(AppError):
    """Kesalahan saat memesan kursi / membatalkan pemesanan."""
