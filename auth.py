"""
auth.py
=======
MODUL AUTENTIKASI: registrasi, login, dan pengamanan password.

=== KONSEP PENTING ===
1. Password TIDAK BOLEH disimpan apa adanya (plaintext). Jika database bocor,
   semua password pengguna ikut bocor. Karena itu password diubah menjadi
   "hash" memakai PBKDF2-HMAC-SHA256 + SALT acak (library hashlib, bawaan Python).
2. SALT = teks acak yang ditambahkan sebelum hashing. Dengan salt berbeda tiap
   user, dua orang dengan password sama tetap menghasilkan hash berbeda.
3. Verifikasi login: password yang diketik di-hash ulang dengan SALT milik
   user, lalu dibandingkan dengan hash tersimpan memakai hmac.compare_digest
   (perbandingan aman dari serangan timing).
4. ROLE: 'admin' (mengelola film/jadwal/promo & melihat semua laporan) dan
   'pelanggan' (memesan tiket & melihat riwayat sendiri).

PIC: Aul (autentikasi & keamanan password)
"""

import hashlib
import hmac
import re
import secrets
from datetime import datetime

from database import get_connection
from errors import AuthError

# Jumlah iterasi PBKDF2: makin besar makin lambat ditebak, tapi login tetap cepat.
ITERASI_PBKDF2 = 120_000

# Username: 3-20 karakter, hanya huruf kecil, angka, garis bawah, titik.
POLA_USERNAME = re.compile(r"^[a-z0-9_.]{3,20}$")


def hash_password(password, salt=None):
    """
    Mengubah password menjadi hash + salt.

    pbkdf2_hmac(nama_hash, password_bytes, salt_bytes, jumlah_iterasi)
    -> menghasilkan kunci (bytes), lalu .hex() mengubahnya jadi teks hex.

    Jika `salt` tidak diberikan, buat salt acak baru (secrets.token_hex(16)).
    Mengembalikan tuple: (hash_hex, salt_hex).
    """
    if salt is None:
        salt = secrets.token_hex(16)
    turunan = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERASI_PBKDF2)
    return turunan.hex(), salt


def verifikasi_password(password, hash_hex, salt_hex):
    """Mencocokkan password dengan hash + salt yang tersimpan (True/False)."""
    hash_baru, _ = hash_password(password, salt_hex)
    return hmac.compare_digest(hash_baru, hash_hex)


def _baris_ke_user(baris):
    """Mengubah baris database menjadi dict user yang AMAN (tanpa hash/salt)."""
    return {
        "id": baris["id"],
        "nama": baris["nama"],
        "username": baris["username"],
        "role": baris["role"],
    }


def register(nama, username, password):
    """
    Mendaftarkan pelanggan baru.

    Validasi:
    - nama tidak boleh kosong,
    - username dinormalisasi huruf kecil dan harus cocok POLA_USERNAME,
    - password minimal 6 karakter,
    - username belum terpakai (UNIQUE di database).

    Role selalu 'pelanggan' (admin tidak boleh dibuat lewat form publik).
    Mengembalikan dict user (tanpa password) atau melempar AuthError.
    """
    nama = (nama or "").strip()
    username = (username or "").strip().lower()

    if not nama:
        raise AuthError("Nama lengkap wajib diisi.")
    if not POLA_USERNAME.match(username):
        raise AuthError(
            "Username 3-20 karakter, hanya huruf kecil, angka, titik, atau garis bawah.")
    if not password or len(password) < 6:
        raise AuthError("Password minimal 6 karakter.")

    hash_hex, salt = hash_password(password)
    koneksi = get_connection()
    try:
        kursor = koneksi.execute(
            "INSERT INTO users (nama, username, password_hash, salt, role, created_at) "
            "VALUES (?, ?, ?, ?, 'pelanggan', ?)",
            (nama, username, hash_hex, salt,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        koneksi.commit()
        return {"id": kursor.lastrowid, "nama": nama, "username": username,
                "role": "pelanggan"}
    except Exception as e:
        koneksi.rollback()
        # Pesan "UNIQUE constraint failed" dari SQLite diterjemahkan ke pesan ramah.
        if "UNIQUE" in str(e).upper():
            raise AuthError("Username sudah digunakan.") from e
        raise AuthError("Registrasi gagal disimpan.") from e
    finally:
        koneksi.close()


def login(username, password):
    """
    Memeriksa username + password.

    Jika cocok -> mengembalikan dict user.
    Jika tidak -> melempar AuthError dengan pesan umum (tidak memberi tahu
    apakah username-nya yang salah atau password-nya yang salah).
    """
    username = (username or "").strip().lower()
    if not username or not password:
        raise AuthError("Username dan password wajib diisi.")

    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    finally:
        koneksi.close()

    if baris is None or not verifikasi_password(
            password, baris["password_hash"], baris["salt"]):
        raise AuthError("Username atau password salah.")
    return _baris_ke_user(baris)


def get_user_by_id(user_id):
    """Mengambil data user berdasarkan id (dict tanpa password) atau None."""
    koneksi = get_connection()
    try:
        baris = koneksi.execute(
            "SELECT id, nama, username, role FROM users WHERE id = ?",
            (user_id,)).fetchone()
    finally:
        koneksi.close()
    return dict(baris) if baris else None
