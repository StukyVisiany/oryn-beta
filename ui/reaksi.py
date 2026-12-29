"""Oryn nyeletuk saat ada plugin baru. Semua lokal, tidak memakai AI."""
import json
import math
import random
import time
from pathlib import Path

from PyQt6.QtCore import Qt, QRectF, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from ui.hantu import gambar_hantu

PLUGIN = Path(__file__).resolve().parent.parent / "plugins"
INGATAN = Path.home() / ".config" / "oryn" / "plugin_dikenal.json"
MINGGU = 7 * 24 * 3600

CELETUK = {
    "bingung": ["Apa ini... {nama}?", "Eh, ada {nama} nempel di badanku. Apa ini...",
                "{nama}? Perasaan tadi aku belum bisa itu."],
    "kesal": ["Tambah apa lagi sih... {nama}?", "{nama} lagi? Aku hantu, bukan lemari.",
              "Iya iya, {nama}. Besok apa, suruh masak?"],
}
DICOLEK = ["Apa colek-colek.", "Masih kupelajari, sabar.", "Geli tahu.", "Hmm. Aku curiga sama fitur ini."]


def _cek_baru():
    """(suasana, teks) kalau ada plugin baru, selain itu None."""
    sekarang = sorted(f.stem for f in PLUGIN.glob("*.py") if not f.name.startswith("_"))
    try:
        ingat = json.loads(INGATAN.read_text(encoding="utf-8"))
        lama, riwayat = set(ingat["dikenal"]), list(ingat["waktu"])
    except (OSError, ValueError, KeyError, TypeError):
        lama, riwayat = set(sekarang), []  # pertama kali: hafalkan saja
    baru = [n for n in sekarang if n not in lama]
    batas = time.time() - MINGGU
    riwayat = [t for t in riwayat if t > batas] + [time.time()] * len(baru)
    try:
        INGATAN.parent.mkdir(parents=True, exist_ok=True)
        INGATAN.write_text(json.dumps({"dikenal": sekarang, "waktu": riwayat}), encoding="utf-8")
    except OSError:
        return None
    if not baru:
        return None
    suasana = "kesal" if len(riwayat) >= 3 else "bingung"  # 3 dalam seminggu = sering
    nama = ", ".join(n.replace("_", " ") for n in baru[:3])
    return suasana, random.choice(CELETUK[suasana]).format(nama=nama)


class Nyeletuk(QWidget):
    def __init__(self, suasana: str, teks: str, gelap, ucap):
        super().__init__()
        self.suasana, self.teks = suasana, teks
        self.gelap, self.ucap = gelap, ucap  # gelap: fungsi, mengikuti mode jendela
        self.fase = 0
        self.setFixedHeight(76)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._anim = QTimer(self)
        self._anim.timeout.connect(self._langkah)
        self._anim.start(70)
        self._tutup = QTimer(self)
        self._tutup.setSingleShot(True)
        self._tutup.timeout.connect(self._selesai)
        self._tutup.start(9000)

    def _langkah(self):
        self.fase += 1
        self.update()

    def _selesai(self):
        self._anim.stop()
        self.hide()
        self.deleteLater()

    def mousePressEvent(self, event):
        self.teks = random.choice(DICOLEK)
        self.ucap(self.teks)
        self._tutup.start(5000)
        event.accept()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        gelap = self.gelap()
        kesal = self.suasana == "kesal"

        p.save()
        if kesal:  # gemetar
            p.translate(36 + (2 if self.fase % 2 else -2), 42)
        else:  # miring kanan kiri, bingung
            p.translate(36, 42 + math.sin(self.fase / 5) * 3)
            p.rotate(math.sin(self.fase / 7) * 16)
        gambar_hantu(p, -24, -26, 4, gelap, kedip=self.fase % 30 < 2)
        p.restore()

        huruf = QFont("Noto Sans")
        huruf.setBold(True)
        huruf.setPixelSize(18)
        p.setFont(huruf)
        p.setPen(QColor("#f87171" if kesal else "#fbbf24"))
        p.drawText(58, 20 + round(math.sin(self.fase / 3) * 3), "#!" if kesal else "?")

        huruf.setPixelSize(14)
        p.setFont(huruf)
        kotak = QRectF(82, 12, self.width() - 90, 52)
        p.setPen(QPen(QColor("#f87171" if kesal else "#93d5ff"), 1.5))
        p.setBrush(QColor(26, 31, 50, 230) if gelap else QColor(255, 255, 255, 235))
        p.drawRoundedRect(kotak, 14, 14)
        p.setPen(QColor("#ffffff" if gelap else "#0f172a"))
        p.drawText(kotak.adjusted(14, 4, -10, -4),
                   Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap, self.teks)


def pasang(win, box, ucap):
    """Taruh celetukan di atas area chat kalau ada plugin baru."""
    hasil = _cek_baru()
    if hasil:
        box.insertWidget(1, Nyeletuk(*hasil, lambda: win._gelap_aktif, ucap))
        ucap(hasil[1])
