"""
buat_laporan_docx.py
=====================
Mengubah file LAPORAN.md menjadi LAPORAN.docx (Word) yang siap dikumpulkan.

Fitur yang didukung konversi ini:
- Judul (#), sub-judul (##, ###)
- Paragraf biasa
- Tabel (baris diawali '|')
- Daftar berpoin (- ) dan bernomor (1. )
- Blok kode (dibatasi ```)
- Kutipan (>)
- Teks tebal (**...**) dan kode sebaris (`...`)

Jalankan:  python3.12 buat_laporan_docx.py
"""

import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

SUMBER = "LAPORAN.md"
TUJUAN = "LAPORAN.docx"


def tambah_inline(paragraf, teks):
    """Menambahkan teks ke paragraf sambil mengenali **tebal** dan `kode`."""
    # Pecah berdasarkan penanda ** dan `
    bagian = re.split(r"(\*\*.+?\*\*|`.+?`)", teks)
    for b in bagian:
        if not b:
            continue
        if b.startswith("**") and b.endswith("**"):
            run = paragraf.add_run(b[2:-2])
            run.bold = True
        elif b.startswith("`") and b.endswith("`"):
            run = paragraf.add_run(b[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
        else:
            paragraf.add_run(b)


def buat_sampul(doc):
    """Membuat halaman sampul (cover) laporan."""
    for _ in range(3):
        doc.add_paragraph()

    def tengah(teks, ukuran, tebal=True, warna=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(teks)
        r.font.size = Pt(ukuran)
        r.bold = tebal
        if warna:
            r.font.color.rgb = warna
        return p

    tengah("LAPORAN PROYEK AKHIR PEMROGRAMAN", 16)
    doc.add_paragraph()
    tengah("SISTEM PEMESANAN TIKET BIOSKOP", 22, warna=RGBColor(0x1F, 0x4E, 0x79))
    tengah('"CINEMA XXI"', 22, warna=RGBColor(0x1F, 0x4E, 0x79))
    for _ in range(4):
        doc.add_paragraph()
    tengah("Disusun oleh:", 12, tebal=False)
    for nama in ("Aul", "Fadil", "Ilham", "Raka", "Shohib"):
        tengah(f"{nama}  -  NIM: ________________________", 12, tebal=False)
    tengah("Kelas  : ______________________________", 12, tebal=False)
    for _ in range(4):
        doc.add_paragraph()
    tengah("Mata Kuliah: Dasar Pemrograman", 12)
    tengah("Program Studi Teknik Informatika", 12, tebal=False)
    doc.add_page_break()


def parse_baris_tabel(baris):
    """Memecah satu baris tabel markdown menjadi list sel."""
    sel = baris.strip().strip("|").split("|")
    return [s.strip() for s in sel]


def konversi():
    with open(SUMBER, "r", encoding="utf-8") as f:
        baris_list = f.read().splitlines()

    doc = Document()

    # Atur font dasar dokumen
    gaya_normal = doc.styles["Normal"]
    gaya_normal.font.name = "Times New Roman"
    gaya_normal.font.size = Pt(12)

    # Atur margin
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1.1)
        section.right_margin = Inches(1)

    buat_sampul(doc)

    # Mulai render dari bagian DAFTAR ISI (lewati judul yang sudah jadi sampul)
    mulai = 0
    for i, b in enumerate(baris_list):
        if b.strip().upper() == "## DAFTAR ISI":
            mulai = i
            break

    i = mulai
    dalam_kode = False
    while i < len(baris_list):
        b = baris_list[i]

        # ---- Blok kode ``` ----
        if b.strip().startswith("```"):
            dalam_kode = not dalam_kode
            i += 1
            continue
        if dalam_kode:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(b if b else " ")
            r.font.name = "Consolas"
            r.font.size = Pt(9)
            p.paragraph_format.left_indent = Inches(0.25)
            i += 1
            continue

        kosong = not b.strip()

        # ---- Tabel ----
        if b.strip().startswith("|"):
            blok = []
            while i < len(baris_list) and baris_list[i].strip().startswith("|"):
                blok.append(baris_list[i])
                i += 1
            header = parse_baris_tabel(blok[0])
            data = [parse_baris_tabel(x) for x in blok[1:]
                    if not re.match(r"^\|[\s:\-|]+\|$", x.strip())]
            tabel = doc.add_table(rows=1, cols=len(header))
            tabel.style = "Table Grid"
            tabel.alignment = WD_TABLE_ALIGNMENT.CENTER
            for j, h in enumerate(header):
                cell = tabel.rows[0].cells[j]
                cell.text = ""
                run = cell.paragraphs[0].add_run(h)
                run.bold = True
            for row in data:
                cells = tabel.add_row().cells
                for j, val in enumerate(row):
                    if j < len(cells):
                        cells[j].text = ""
                        tambah_inline(cells[j].paragraphs[0], val)
            doc.add_paragraph()
            continue

        # ---- Heading ----
        if b.startswith("#"):
            level = len(b) - len(b.lstrip("#"))
            teks = b.lstrip("#").strip()
            h = doc.add_heading(level=min(level, 4))
            if level == 1:
                h.paragraph_format.page_break_before = True
            run = h.add_run(teks)
            run.font.name = "Times New Roman"
            run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
            i += 1
            continue

        # ---- Garis pemisah ----
        if b.strip() == "---":
            i += 1
            continue

        # ---- Kutipan ----
        if b.strip().startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            r = p.add_run(b.strip().lstrip(">").strip())
            r.italic = True
            r.font.color.rgb = RGBColor(0x7F, 0x8C, 0x8D)
            i += 1
            continue

        # ---- Daftar berpoin ----
        m_bullet = re.match(r"^\s*[-*]\s+(.*)", b)
        if m_bullet:
            p = doc.add_paragraph(style="List Bullet")
            tambah_inline(p, m_bullet.group(1))
            i += 1
            continue

        # ---- Daftar bernomor ----
        m_num = re.match(r"^\s*\d+\.\s+(.*)", b)
        if m_num:
            p = doc.add_paragraph(style="List Number")
            tambah_inline(p, m_num.group(1))
            i += 1
            continue

        # ---- Paragraf biasa ----
        if kosong:
            i += 1
            continue
        p = doc.add_paragraph()
        tambah_inline(p, b.strip())
        i += 1

    doc.save(TUJUAN)
    print(f"Berhasil membuat {TUJUAN}")


if __name__ == "__main__":
    konversi()
