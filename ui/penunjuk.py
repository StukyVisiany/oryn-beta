"""Lingkaran berdenyut dan hantu di titik yang harus diklik. Proses terpisah."""
import math
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QPoint, QRectF, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget

from ui.hantu import gambar_hantu

LEBAR, TINGGI = 220, 170
PUSAT = QPoint(110, 60)


class Penunjuk(QWidget):
    def __init__(self, label: str):
        super().__init__()
        self.label = label
        self.fase = 0
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.X11BypassWindowManagerHint  # supaya posisinya persis
            | Qt.WindowType.WindowTransparentForInput)  # klik tembus ke aplikasi
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(LEBAR, TINGGI)
        timer = QTimer(self)
        timer.timeout.connect(self.langkah)
        timer.start(60)

    def langkah(self):
        self.fase += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = 24 + math.sin(self.fase / 3) * 5
        for warna, tebal in (("#1a1f32", 7), ("#86efac", 3)):
            p.setPen(QPen(QColor(warna), tebal))
            p.drawEllipse(PUSAT, round(r), round(r))
        gambar_hantu(p, 142, 62 + round(math.sin(self.fase / 4) * 4), 3)

        huruf = QFont()
        huruf.setPixelSize(13)
        huruf.setBold(True)
        p.setFont(huruf)
        kotak = QRectF(10, 122, LEBAR - 20, 30)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(26, 31, 50, 235))
        p.drawRoundedRect(kotak, 10, 10)
        p.setPen(QColor("#ffffff"))
        p.drawText(kotak, Qt.AlignmentFlag.AlignCenter,
                   p.fontMetrics().elidedText(self.label, Qt.TextElideMode.ElideRight, LEBAR - 36))


def main():
    x, y, label = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    app = QApplication([sys.argv[0], "-platform", "xcb"])
    area = app.primaryScreen().virtualGeometry()  # gabungan semua monitor
    with (Path.home() / ".cache" / "oryn-pandu.log").open("a", encoding="utf-8") as f:
        monitor = [(m.name(), m.geometry().getRect()) for m in app.screens()]
        f.write(f"  titik akhir: {x},{y} | monitor: {monitor}\n")
    jendela = Penunjuk(label)
    jendela.move(area.x() + round(x * area.width() / 1000) - PUSAT.x(),
                 area.y() + round(y * area.height() / 1000) - PUSAT.y())
    jendela.show()
    QTimer.singleShot(10000, app.quit)
    app.exec()


if __name__ == "__main__":
    main()
