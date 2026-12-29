"""Hantu piksel: wujud Oryn di chat dan tray."""
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QPainter

BADAN = (
    "....####....",
    "..########..",
    ".##########.",
    ".##########.",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "##.##..##.##",
    "#...#..#...#",
)


def gambar_hantu(p: QPainter, x: float, y: float, sel: float, gelap: bool = True, kedip: bool = False):
    """Lebar 12 x sel, tinggi 13 x sel."""
    def kotak(kolom, baris, lebar, tinggi, warna):
        p.fillRect(QRectF(x + kolom * sel, y + baris * sel, lebar * sel, tinggi * sel), QColor(warna))

    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)  # tepi piksel tetap tajam
    for baris, isi in enumerate(BADAN):
        for kolom, c in enumerate(isi):
            if c == "#":
                kotak(kolom, baris, 1, 1, "#93d5ff" if gelap else "#3b82f6")
    for kolom in (2, 7):
        if kedip:
            kotak(kolom, 6, 3, 1, "#1a1f32")
        else:
            kotak(kolom, 4, 3, 4, "#1a1f32")
            kotak(kolom, 4, 1, 1, "#ffffff")
    kotak(5, 9, 2, 1, "#1a1f32")  # mulut
    for kolom in (1, 9):
        kotak(kolom, 8, 2, 1, "#fda4af")  # pipi
    p.restore()
