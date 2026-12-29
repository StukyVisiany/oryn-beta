"""Area chat: gelembung user di kanan, AI di kiri, dengan animasi saat mode berubah."""
import json
import math
import os
from pathlib import Path

from PyQt6.QtCore import Qt, QRectF, QPointF, QTimer, QVariantAnimation
from PyQt6.QtGui import (QAbstractTextDocumentLayout, QColor, QFont, QPainter,
                         QPainterPath, QPalette, QPen, QTextDocument, QTextOption)
from PyQt6.QtWidgets import QApplication, QLabel, QScrollArea, QVBoxLayout, QWidget

from ui.hantu import gambar_hantu

RIWAYAT_SEMENTARA = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache") / "oryn-chat.json"
PAD_X, PAD_Y, RUANG = 14, 9, 8
AVATAR = 32  # ruang untuk hantu di samping balasan Oryn

# (latar, garis, teks) per mode
WARNA = {
    True: {
        "user": ((36, 92, 150, 215), (147, 213, 255, 170), (240, 249, 255, 255)),
        "ai": ((30, 84, 66, 215), (166, 247, 200, 150), (236, 253, 245, 255)),
        "error": ((110, 36, 54, 220), (243, 139, 168, 180), (255, 228, 234, 255)),
    },
    False: {
        "user": ((214, 236, 255, 240), (29, 78, 216, 120), (11, 45, 90, 255)),
        "ai": ((220, 252, 231, 240), (5, 150, 105, 120), (6, 60, 44, 255)),
        "error": ((255, 226, 232, 240), (190, 18, 60, 130), (136, 19, 55, 255)),
    },
}


def _campur(a: QColor, b: QColor, t: float) -> QColor:
    return QColor(*(round(x + (y - x) * t) for x, y in
                    zip(a.getRgb(), b.getRgb())))


class Gelembung(QWidget):
    def __init__(self, teks: str, jenis: str, gelap: bool, tema: str):
        super().__init__()
        self.teks, self.jenis = teks, jenis
        self.gelap, self.tema = gelap, tema
        self._warna = self._target = self._asal = self._warna_mode()
        self._t = 1.0
        self.setToolTip("Klik dua kali untuk menyalin")

        huruf = QFont("Noto Sans")
        huruf.setPixelSize(14)
        opsi = QTextOption()
        opsi.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self._dok = QTextDocument(self)
        self._dok.setDefaultFont(huruf)
        self._dok.setDefaultTextOption(opsi)
        self._dok.setDocumentMargin(0)
        self._dok.setPlainText(teks)

        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(750)
        self._anim.valueChanged.connect(self._langkah)

    def _warna_mode(self):
        return tuple(QColor(*c) for c in WARNA[self.gelap][self.jenis])

    def _ukur(self):
        maks = max(60, int(self.width() * 0.76) - 2 * PAD_X - (AVATAR if self.jenis == "ai" else 0))
        self._dok.setTextWidth(maks)
        self._dok.setTextWidth(math.ceil(min(maks, self._dok.idealWidth())) + 1)
        tinggi = math.ceil(self._dok.size().height()) + 2 * (PAD_Y + RUANG)
        if tinggi != self.height():
            self.setFixedHeight(tinggi)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._ukur()

    def ganti(self, gelap: bool, tema: str, animasi: bool, jeda: int = 0):
        self.gelap, self.tema = gelap, tema
        self._anim.stop()
        self._asal, self._target = self._warna, self._warna_mode()
        if not animasi:
            self._warna, self._t = self._target, 1.0
            self.update()
            return
        sasaran = self._target

        def mulai():
            if self._target is sasaran:  # belum ada perubahan yang lebih baru
                self._anim.start()

        QTimer.singleShot(jeda, mulai)

    def _langkah(self, t):
        self._t = float(t)
        self._warna = tuple(_campur(a, b, self._t) for a, b in zip(self._asal, self._target))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        lebar = self._dok.textWidth() + 2 * PAD_X
        tinggi = self._dok.size().height() + 2 * PAD_Y
        x = self.width() - lebar - RUANG if self.jenis == "user" else RUANG
        if self.jenis == "ai":
            # hantu ikut melompat saat mode berganti
            loncat = abs(math.sin(self._t * math.pi * 2)) * (1.0 - self._t) * 8
            gambar_hantu(p, 2, self.height() - RUANG - 26 - loncat, 2, self.gelap)
            x += AVATAR
        kotak = QRectF(x, RUANG, lebar, tinggi)

        # kenyal seperti jeli sambil melompat kecil, lalu mereda
        sisa = 1.0 - self._t
        goyang = math.sin(self._t * math.pi * 4) * sisa
        lompat = abs(math.sin(self._t * math.pi * 2)) * sisa * 6
        pusat = kotak.center()
        p.save()
        p.translate(pusat.x(), pusat.y() - lompat)
        p.scale(1 + 0.05 * goyang, 1 - 0.12 * goyang)
        p.translate(-pusat.x(), -pusat.y())

        radius = 6 if self.tema == "kota_pixel" else 16
        bentuk = QPainterPath()
        bentuk.addRoundedRect(kotak, radius, radius)
        latar, garis, teks = self._warna
        p.fillPath(bentuk, latar)
        p.setPen(QPen(garis, 1))
        p.drawPath(bentuk)

        p.translate(x + PAD_X, RUANG + PAD_Y)
        konteks = QAbstractTextDocumentLayout.PaintContext()
        konteks.palette.setColor(QPalette.ColorRole.Text, teks)
        self._dok.documentLayout().draw(p, konteks)
        p.restore()

        if 0.0 < self._t < 1.0:
            self._percikan(p, kotak)

    def _percikan(self, p: QPainter, kotak: QRectF):
        """Bintang kecil (mode gelap) atau matahari mini (mode terang) yang muncrat."""
        nyala = math.sin(self._t * math.pi)
        warna = QColor(254, 240, 138) if self.gelap else QColor(245, 158, 11)
        warna.setAlphaF(max(0.0, min(1.0, nyala)))
        sudut_x = kotak.left() if self.jenis == "user" else kotak.right()
        arah = -1 if self.jenis == "user" else 1
        for dx, dy, besar in ((4, -2, 6), (16, 10, 4), (8, 22, 3)):
            c = QPointF(sudut_x + arah * dx * self._t, kotak.top() + dy - 6 * self._t)
            r = besar * nyala
            p.setPen(QPen(warna, 2))
            p.drawLine(c + QPointF(-r, 0), c + QPointF(r, 0))
            p.drawLine(c + QPointF(0, -r), c + QPointF(0, r))
            if not self.gelap:
                d = r * 0.6
                p.drawLine(c + QPointF(-d, -d), c + QPointF(d, d))
                p.drawLine(c + QPointF(-d, d), c + QPointF(d, -d))

    def mousePressEvent(self, event):
        event.accept()  # jangan geser jendela saat mengklik chat

    def mouseDoubleClickEvent(self, event):
        QApplication.clipboard().setText(self.teks)


class HantuMikir(QWidget):
    """Hantu melayang dan berkedip selama menunggu balasan."""

    def __init__(self, area):
        super().__init__()
        self.area = area
        self._fase = 0
        self.setFixedHeight(46)
        self._timer = QTimer(self)
        self._timer.setInterval(120)  # hemat CPU
        self._timer.timeout.connect(self._langkah)
        self._timer.start()

    def _langkah(self):
        self._fase += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        gelap = self.area.gelap
        naik = round(math.sin(self._fase / 2) * 4)
        gambar_hantu(p, 8, 9 + naik, 2, gelap, kedip=self._fase % 18 == 0)
        warna = QColor("#93d5ff" if gelap else "#3b82f6")
        for i in range(3):
            tinggi = 4 if (self._fase // 2) % 3 == i else 0
            p.fillRect(44 + i * 12, 24 - tinggi, 6, 6, warna)


class AreaChat(QScrollArea):
    def __init__(self, gelap: bool, tema: str, parent=None):
        super().__init__(parent)
        self.gelap, self.tema = gelap, tema
        self.riwayat = []
        self._hantu = None
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        isi = QWidget()
        isi.setObjectName("IsiChat")
        self._tata = QVBoxLayout(isi)
        self._tata.setContentsMargins(0, 0, 0, 0)
        self._tata.setSpacing(0)
        self._kosong = QLabel("Mau dibantu apa?")
        self._tata.addWidget(self._kosong)
        self._tata.addStretch()
        self.setWidget(isi)
        isi.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)

        bar = self.verticalScrollBar()
        bar.rangeChanged.connect(lambda _a, maks: bar.setValue(maks))
        self._gaya_scrollbar()
        self._muat()

    def _gaya_scrollbar(self):
        pegangan = "rgba(255, 255, 255, 80)" if self.gelap else "rgba(20, 24, 36, 80)"
        radius = 0 if self.tema == "kota_pixel" else 4
        self.setStyleSheet(f"""
            QScrollArea {{ background: transparent; border: none; }}
            QWidget#IsiChat {{ background: transparent; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: {pegangan}; border-radius: {radius}px; min-height: 28px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        """)

    def tambah(self, teks: str, jenis: str):
        """jenis: 'user', 'ai', atau 'error'."""
        self._kosong.hide()
        self.riwayat.append([teks, jenis])
        gelembung = Gelembung(teks, jenis, self.gelap, self.tema)
        self._tata.insertWidget(self._tata.count() - 1, gelembung)

    def mikir(self, aktif: bool):
        if aktif and self._hantu is None:
            self._kosong.hide()
            self._hantu = HantuMikir(self)
            self._tata.insertWidget(self._tata.count() - 1, self._hantu)
        elif not aktif and self._hantu is not None:
            self._hantu.hide()
            self._hantu.deleteLater()
            self._hantu = None

    def atur_tampilan(self, gelap: bool, tema: str, animasi: bool):
        if (gelap, tema) == (self.gelap, self.tema):
            return
        self.gelap, self.tema = gelap, tema
        self._gaya_scrollbar()
        semua = self.findChildren(Gelembung)
        terlihat = [g for g in semua if not g.visibleRegion().isEmpty()]
        for g in semua:
            if g not in terlihat:
                g.ganti(gelap, tema, False)
        for i, g in enumerate(terlihat):
            g.ganti(gelap, tema, animasi, jeda=i * 70)

    def simpan(self):
        """Titipkan chat sebelum auto-reload."""
        try:
            RIWAYAT_SEMENTARA.parent.mkdir(parents=True, exist_ok=True)
            RIWAYAT_SEMENTARA.touch(mode=0o600)
            RIWAYAT_SEMENTARA.write_text(json.dumps(self.riwayat[-50:]), encoding="utf-8")
        except OSError:
            pass

    def _muat(self):
        try:
            data = json.loads(RIWAYAT_SEMENTARA.read_text(encoding="utf-8"))
            RIWAYAT_SEMENTARA.unlink()
            for teks, jenis in data:
                self.tambah(teks, jenis)
        except (OSError, ValueError):
            pass

    def mousePressEvent(self, event):
        event.accept()
