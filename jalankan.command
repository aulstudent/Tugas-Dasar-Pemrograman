#!/bin/zsh
# Launcher Sistem Pemesanan Tiket Bioskop
# Menggunakan Python 3.12 (Homebrew) yang punya Tk modern (Tk 9.1).
# JANGAN pakai /usr/bin/python3 (Tk 8.5) karena tampilan akan kosong.

cd "$(dirname "$0")"
echo "Menjalankan dengan Python 3.12 (Tk modern)..."
/opt/homebrew/bin/python3.12 main.py
