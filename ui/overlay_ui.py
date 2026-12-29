import os
import sys
import re
import json
import ctypes
import html
import math
import random
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from PyQt6.QtWidgets import (QInputDialog, QMenu, 
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPoint, QRect, QRectF, QFileSystemWatcher, QTimer, QEvent
from PyQt6.QtGui import QPainter, QColor, QLinearGradient, QBrush, QPen, QPixmap
from core.voice_io import bicara_tts, dengarkan_mic, hentikan_suara, suara_terpilih, SUARA, kunci_fish, id_suara_fish, simpan_fish
from ui.chat_gelembung import AreaChat
from ui.tray import pasang_tray
from plugins import api_key

CONFIG_PATH = Path.home() / ".config" / "oryn-beta.json"


def _muat_config() -> dict:
    default_cfg = {
        "tts_aktif": True,
        "mode_tampilan": "ikuti_waktu",  # terang | gelap | ikuti_sistem | ikuti_waktu
        "tema": "liquid_glass",          # liquid_glass | kota_pixel
    }
    try:
        if CONFIG_PATH.exists():
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default_cfg.update(data)
    except Exception:
        pass
    return default_cfg


def _simpan_config(cfg: dict):
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


def _deteksi_gelap_sistem() -> bool:
    app = QApplication.instance()
    if app:
        try:
            bg = app.palette().color(app.palette().ColorRole.Window)
            if bg.lightnessF() < 0.45:
                return True
            if bg.lightnessF() > 0.55:
                return False
        except Exception:
            pass

    if shutil.which("kreadconfig6"):
        try:
            out = subprocess.check_output(
                ["kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "ColorScheme"],
                text=True, stderr=subprocess.DEVNULL
            ).strip().lower()
            if "dark" in out or "breeze dark" in out:
                return True
            if "light" in out or "breeze light" in out:
                return False
        except Exception:
            pass

    if shutil.which("gsettings"):
        try:
            out = subprocess.check_output(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                text=True, stderr=subprocess.DEVNULL
            ).strip().lower()
            if "dark" in out:
                return True
            if "light" in out:
                return False
        except Exception:
            pass

    return True


def _deteksi_gelap_waktu() -> bool:
    jam = datetime.now().hour
    return jam >= 18 or jam < 6


def _pakai_mode_gelap(mode: str) -> bool:
    if mode == "gelap":
        return True
    if mode == "terang":
        return False
    if mode == "ikuti_sistem":
        return _deteksi_gelap_sistem()
    return _deteksi_gelap_waktu()


def _buat_stylesheet(gelap: bool, tema: str) -> str:
    if tema == "kota_pixel":
        if gelap:
            card_bg = "rgba(15, 20, 42, 130)"
            teks = "#f8fafc"
            teks_redup = "rgba(248, 250, 252, 150)"
            input_bg = "rgba(15, 23, 42, 140)"
            input_border = "rgba(186, 230, 253, 85)"
            btn_bg = "rgba(30, 41, 59, 150)"
            btn_hover = "rgba(51, 65, 85, 195)"
            kirim_bg = "rgba(125, 211, 252, 230)"
            kirim_fg = "#082f49"
            kirim_hover = "#bae6fd"
        else:
            card_bg = "rgba(255, 255, 255, 115)"
            teks = "#0f172a"
            teks_redup = "rgba(15, 23, 42, 150)"
            input_bg = "rgba(255, 255, 255, 165)"
            input_border = "rgba(15, 23, 42, 55)"
            btn_bg = "rgba(255, 255, 255, 155)"
            btn_hover = "rgba(255, 255, 255, 210)"
            kirim_bg = "rgba(2, 132, 199, 230)"
            kirim_fg = "#ffffff"
            kirim_hover = "#0369a1"
    else:
        if gelap:
            card_bg = """qlineargradient(
                x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(48, 52, 70, 150),
                stop:1 rgba(22, 24, 36, 175)
            )"""
            teks = "#ffffff"
            teks_redup = "rgba(255, 255, 255, 145)"
            input_bg = "rgba(255, 255, 255, 30)"
            input_border = "rgba(255, 255, 255, 50)"
            btn_bg = "rgba(255, 255, 255, 32)"
            btn_hover = "rgba(255, 255, 255, 68)"
            kirim_bg = "rgba(255, 255, 255, 225)"
            kirim_fg = "#1b1d2a"
            kirim_hover = "#ffffff"
        else:
            card_bg = """qlineargradient(
                x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(255, 255, 255, 185),
                stop:1 rgba(226, 234, 248, 175)
            )"""
            teks = "#141824"
            teks_redup = "rgba(20, 24, 36, 145)"
            input_bg = "rgba(255, 255, 255, 135)"
            input_border = "rgba(20, 24, 36, 45)"
            btn_bg = "rgba(255, 255, 255, 125)"
            btn_hover = "rgba(255, 255, 255, 180)"
            kirim_bg = "rgba(29, 78, 216, 225)"
            kirim_fg = "#ffffff"
            kirim_hover = "#1e40af"

    return f"""
        QWidget#GlassCard {{
            background-color: {card_bg};
            border: 1px solid rgba(255, 255, 255, 80);
            border-radius: 22px;
        }}
        QLabel {{
            color: {teks};
            font-family: 'Noto Sans', sans-serif;
            border: none;
            background: transparent;
        }}
        QTextEdit {{
            background: transparent;
            color: {teks};
            border: none;
            padding: 6px 2px;
            font-family: 'Noto Sans', sans-serif;
            font-size: 14px;
            selection-background-color: rgba(137, 180, 250, 120);
        }}
        QLineEdit {{
            background-color: {input_bg};
            color: {teks};
            border: 1px solid {input_border};
            border-radius: 17px;
            padding: 0 14px;
            min-height: 34px;
            max-height: 34px;
            font-size: 13px;
        }}
        QLineEdit:focus {{
            border: 1px solid {teks_redup};
        }}
        QPushButton {{
            background-color: {btn_bg};
            color: {teks};
            border: 1px solid {input_border};
            border-radius: 15px;
            padding: 0 12px;
            min-height: 30px;
            max-height: 30px;
            font-size: 12px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {btn_hover};
        }}
        QPushButton:pressed {{
            background-color: {input_bg};
        }}
        QPushButton#TombolKirim {{
            background-color: {kirim_bg};
            color: {kirim_fg};
            border: none;
            border-radius: 17px;
            padding: 0 18px;
            min-height: 34px;
            max-height: 34px;
            font-size: 13px;
            font-weight: bold;
        }}
        QPushButton#TombolKirim:hover {{
            background-color: {kirim_hover};
        }}
        QPushButton#TombolAksi {{
            border-radius: 17px;
            min-height: 34px;
            max-height: 34px;
            font-size: 12px;
        }}
    """


MARGIN, RADIUS = 0, 22


def _buat_app():
    """Jalankan lewat XWayland supaya permintaan blur ke KWin bisa dipasang."""
    app = QApplication.instance()
    if app:
        return app
    argv = list(sys.argv)
    if os.environ.get("DISPLAY") and shutil.which("xprop"):
        argv += ["-platform", "xcb"]
    return QApplication(argv)


def _area_blur_bulat(lebar: int, tinggi: int, radius: int = RADIUS) -> list:
    """Persegi panjang blur mengikuti sudut membulat, satu per baris piksel."""
    if lebar <= 0 or tinggi <= 0:
        return []
    r = max(0, min(radius, lebar // 2, tinggi // 2))
    if r == 0:
        return [0, 0, lebar, tinggi]

    kotak = [0, r, lebar, max(0, tinggi - 2 * r)]
    for i in range(r):
        dalam = r - round((r ** 2 - (r - i - 0.5) ** 2) ** 0.5)
        w_baris = max(1, lebar - 2 * dalam)
        kotak += [dalam, i, w_baris, 1]
        kotak += [dalam, tinggi - 1 - i, w_baris, 1]
    return kotak


def _set_blur_x11(wid: int, area: list) -> bool:
    """Tulis properti blur KWin lewat libX11 (xprop membatasi 64 angka)."""
    try:
        x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XInternAtom.restype = ctypes.c_ulong
        x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        x.XChangeProperty.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
            ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
        ]
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    except (OSError, AttributeError):
        return False
    layar = x.XOpenDisplay(None)
    if not layar:
        return False
    atom = x.XInternAtom(layar, b"_KDE_NET_WM_BLUR_BEHIND_REGION", 0)
    data = (ctypes.c_long * len(area))(*area)
    # 6 = CARDINAL, 32 = format, 0 = PropModeReplace
    x.XChangeProperty(layar, wid, atom, 6, 32, 0, data, len(area))
    x.XCloseDisplay(layar)
    return True


class PixelFadeWaveTransition(QWidget):
    """Mengungkap tampilan baru secara bertahap mengikuti gelombang pixel dari kiri ke kanan."""

    selesai_transisi = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self._pixmap_lama: QPixmap | None = None
        self._pixmap_baru: QPixmap | None = None
        self._gelap_baru = True
        self._progress = 0.0
        self._aktif = False
        self._timer = QTimer(self)
        self._timer.setInterval(22)
        self._timer.timeout.connect(self._langkah)
        self.hide()

    def mulai(self, pixmap_lama: QPixmap, pixmap_baru: QPixmap, gelap_baru: bool):
        if pixmap_lama.isNull() or pixmap_baru.isNull():
            self.selesai_transisi.emit()
            return
        self._pixmap_lama = pixmap_lama
        self._pixmap_baru = pixmap_baru
        self._gelap_baru = gelap_baru
        self._progress = 0.0
        self._aktif = True
        self.setGeometry(self.parent().rect() if self.parent() else self.rect())
        self.raise_()
        self.show()
        self._timer.start()

    def hentikan(self):
        if self._aktif:
            self._timer.stop()
            self._aktif = False
            self.hide()
            self.selesai_transisi.emit()

    def _langkah(self):
        self._progress += 0.06
        if self._progress >= 1.15:
            self._timer.stop()
            self._aktif = False
            self.hide()
            self.selesai_transisi.emit()
            return
        self.update()

    def _warna_gelombang(self, r: int, c: int, alpha: int) -> QColor:
        if self._gelap_baru:
            # Perpaduan cyan, biru lembut, dan ungu lembut
            palet = (
                QColor(103, 232, 249, alpha),
                QColor(129, 140, 248, alpha),
                QColor(192, 132, 252, alpha),
            )
        else:
            # Perpaduan biru langit, mint lembut, dan krem hangat
            palet = (
                QColor(125, 211, 252, alpha),
                QColor(167, 243, 208, alpha),
                QColor(254, 240, 138, alpha),
            )
        return palet[(c + r) % len(palet)]

    def paintEvent(self, event):
        if not self._aktif or not self._pixmap_lama or not self._pixmap_baru:
            return
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # 1. Tampilan lama sebagai dasar (bagian kanan yang belum dilewati gelombang)
        p.drawPixmap(0, 0, self._pixmap_lama)

        # 2. Sapuan gelombang dari kiri ke kanan (mengikuti arah gerak awan, jalan, dan mobil)
        blok = 16
        cols = max(1, (w + blok - 1) // blok)
        rows = max(1, (h + blok - 1) // blok)
        puncak = self._progress * (cols + 10.0) - 5.0

        p.save()
        batas_x = int(min(w, max(0.0, (puncak - 2.0) * blok)))
        if batas_x > 0:
            p.setClipRect(QRect(0, 0, batas_x, h))
            p.drawPixmap(0, 0, self._pixmap_baru)

        for c in range(cols):
            delta = puncak - float(c)
            if -4.0 <= delta <= 6.0:
                faktor = 1.0 - (abs(delta - 1.0) / 5.5)
                if faktor > 0.45:
                    rect_kolom = QRect(c * blok, 0, blok, h)
                    p.setClipRect(rect_kolom)
                    p.drawPixmap(0, 0, self._pixmap_baru)
        p.restore()

        # 3. Kilau blok pixel bergradasi di garis depan sapuan
        for c in range(cols):
            delta = puncak - float(c)
            if -4.0 <= delta <= 6.0:
                gelombang = 1.0 - (abs(delta - 1.0) / 5.5)
                if gelombang > 0.08:
                    for r in range(rows):
                        # Sedikit variasi ombak vertikal agar tidak kaku
                        ombak = 0.75 + 0.25 * math.sin((r * 0.65) + (self._progress * 6.0))
                        alpha = int(min(195, max(0, gelombang * ombak * 185)))
                        if alpha > 8:
                            p.fillRect(
                                c * blok,
                                r * blok,
                                blok - 1,
                                blok - 1,
                                self._warna_gelombang(r, c, alpha),
                            )

        p.end()

class TombolGarisTiga(QPushButton):
    """Tombol garis 3 dengan animasi berputar saat buka/tutup."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(32, 32)
        self.setToolTip("Menu")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._terbuka = False
        self._sudut = 0.0
        self._target_sudut = 0.0
        self._gelap = True

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._animasi_putar)

    def atur_gelap(self, gelap: bool):
        self._gelap = gelap
        self.update()

    def atur_terbuka(self, terbuka: bool):
        self._terbuka = terbuka
        self._target_sudut = 90.0 if terbuka else 0.0
        self._timer.start()

    def _animasi_putar(self):
        selisih = self._target_sudut - self._sudut
        if abs(selisih) < 1.5:
            self._sudut = self._target_sudut
            self._timer.stop()
        else:
            self._sudut += selisih * 0.28
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        warna_garis = QColor("#f8fafc") if self._gelap else QColor("#0f172a")
        pen = QPen(warna_garis, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        p.save()
        p.translate(cx, cy)
        p.rotate(self._sudut)

        setengah_lebar = 7.0
        jarak_y = 4.5
        for dy in (-jarak_y, 0.0, jarak_y):
            p.drawLine(int(-setengah_lebar), int(dy), int(setengah_lebar), int(dy))

        p.restore()
        p.end()


class ItemMenuLucu(QWidget):
    """Satu item menu berjejer ke bawah dengan gambar sesuai fungsi & animasi lucu saat diklik."""

    diklik = pyqtSignal()

    def __init__(self, jenis_ikon: str, judul: str, subjudul: str, parent=None):
        super().__init__(parent)
        self.jenis_ikon = jenis_ikon
        self.judul = judul
        self.subjudul = subjudul
        self.gelap = True
        self._hover = False
        self._fase_klik = 0.0
        self._sedang_animasi = False

        self.setMinimumWidth(205)
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._timer = QTimer(self)
        self._timer.setInterval(18)
        self._timer.timeout.connect(self._langkah_lucu)

    def atur_gelap(self, gelap: bool):
        self.gelap = gelap
        self.update()

    def set_teks(self, judul: str, subjudul: str):
        self.judul = judul
        self.subjudul = subjudul
        self.update()

    def picu_animasi_lucu(self):
        self._fase_klik = 0.0
        self._sedang_animasi = True
        self._timer.start()

    def _langkah_lucu(self):
        self._fase_klik += 0.24
        if self._fase_klik >= math.pi * 2.5:
            self._fase_klik = 0.0
            self._sedang_animasi = False
            self._timer.stop()
        self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.picu_animasi_lucu()
            self.diklik.emit()
            event.accept()

    def _gambar_ikon(self, p: QPainter, x: float, y: float, ukuran: float):
        p.save()
        p.translate(x + ukuran / 2.0, y + ukuran / 2.0)

        if self._sedang_animasi:
            lompat = -abs(math.sin(self._fase_klik * 1.5)) * 4.5
            goyang = math.sin(self._fase_klik * 3.0) * 16.0
            skala = 1.0 + 0.14 * math.sin(self._fase_klik * 1.5)
            p.translate(0.0, lompat)
            p.rotate(goyang)
            p.scale(skala, skala)

        if self.jenis_ikon == "mode":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor("#fbbf24")))
            p.drawEllipse(QRectF(-8, -8, 13, 13))
            p.setBrush(QBrush(QColor("#93c5fd")))
            p.drawEllipse(QRectF(-1, -3, 9, 9))
        elif self.jenis_ikon == "theme":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor("#7dd3fc")))
            p.drawRoundedRect(QRectF(-8, -7, 16, 14), 3, 3)
            p.setBrush(QBrush(QColor("#38bdf8")))
            p.drawRect(QRectF(-5, -2, 4, 7))
            p.drawRect(QRectF(1, -5, 4, 10))
            p.setBrush(QBrush(QColor("#fde047")))
            p.drawRect(QRectF(2, -3, 2, 2))
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor("#86efac")))
            p.drawRect(QRectF(-7, -3, 4, 6))
            p.drawPolygon([
                QPoint(-3, -3),
                QPoint(3, -7),
                QPoint(3, 7),
                QPoint(-3, 3),
            ])
            pen = QPen(QColor("#86efac"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawArc(QRectF(2, -5, 6, 10), -55 * 16, 110 * 16)

        p.restore()

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.gelap:
            bg = QColor(42, 48, 72, 225) if self._hover else QColor(26, 31, 50, 210)
            border = QColor(166, 227, 255, 130) if self._hover else QColor(255, 255, 255, 55)
            teks_utama = QColor("#ffffff")
            teks_sub = QColor(203, 213, 225, 210)
        else:
            bg = QColor(255, 255, 255, 235) if self._hover else QColor(248, 250, 252, 215)
            border = QColor(2, 132, 199, 130) if self._hover else QColor(15, 23, 42, 45)
            teks_utama = QColor("#0f172a")
            teks_sub = QColor(51, 65, 85, 210)

        p.setBrush(QBrush(bg))
        p.setPen(QPen(border, 1.0))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), 13.0, 13.0)

        self._gambar_ikon(p, 8.0, (h - 24.0) / 2.0, 24.0)

        p.setPen(teks_utama)
        font_utama = p.font()
        font_utama.setBold(True)
        font_utama.setPointSize(9)
        p.setFont(font_utama)
        p.drawText(QRectF(38.0, 5.0, w - 46.0, 18.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.judul)

        p.setPen(teks_sub)
        font_sub = p.font()
        font_sub.setBold(False)
        font_sub.setPointSize(8)
        p.setFont(font_sub)
        p.drawText(QRectF(38.0, 22.0, w - 46.0, 16.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.subjudul)

        p.end()


class MenuDrawerVertikal(QWidget):
    """Panel 4 menu berjejer ke bawah."""

    def __init__(self, item_mode: ItemMenuLucu, item_theme: ItemMenuLucu, item_suara: ItemMenuLucu, item_vokal: ItemMenuLucu, parent=None):
        super().__init__(parent)
        self.gelap = True
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        for it in (item_mode, item_theme, item_suara, item_vokal):
            it.setParent(self)
            layout.addWidget(it)

        self.adjustSize()
        self.hide()

    def atur_gelap(self, gelap: bool):
        self.gelap = gelap
        for child in self.findChildren(ItemMenuLucu):
            child.atur_gelap(gelap)
        self.update()

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.gelap:
            panel_bg = QColor(18, 22, 38, 215)
            panel_border = QColor(166, 227, 255, 85)
        else:
            panel_bg = QColor(241, 245, 249, 215)
            panel_border = QColor(15, 23, 42, 45)

        p.setBrush(QBrush(panel_bg))
        p.setPen(QPen(panel_border, 1.0))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0), 16.0, 16.0)
        p.end()


class KotaPixelCanvas(QWidget):
    """Latar kota pixel hidup yang menyesuaikan mode terang/gelap (ringan via QPainter)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.gelap = True
        self._tick = 0
        self._rng = random.Random(42)

        self._bintang = [
            (self._rng.random(), self._rng.random(), self._rng.randint(0, 12))
            for _ in range(28)
        ]
        self._awan = [
            [self._rng.uniform(0.0, 1.0), self._rng.uniform(0.10, 0.34), self._rng.uniform(44, 72), self._rng.uniform(0.0007, 0.0014)]
            for _ in range(5)
        ]
        self._gedung = self._bangun_gedung()
        self._lampu_jendela = [
            (self._rng.random() < 0.45)
            for _ in range(260)
        ]
        self._mobil = [
            {"x": 0.1, "y": 0.89, "arah": 1, "kecepatan": 0.0045, "warna": "#f87171"},
            {"x": 0.7, "y": 0.93, "arah": -1, "kecepatan": 0.0038, "warna": "#fbbf24"},
        ]

        self._timer = QTimer(self)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._maju_animasi)
        self._timer.start()

    def _bangun_gedung(self):
        rng = random.Random(108)
        items = []
        x = 0.0
        idx = 0
        while x < 1.05:
            w = rng.uniform(0.065, 0.115)
            h = rng.uniform(0.24, 0.50)
            items.append((x, w, h, idx))
            x += w * 0.92
            idx += 1
        return items

    def atur_gelap(self, gelap: bool):
        if self.gelap != gelap:
            self.gelap = gelap
            self.update()

    def _maju_animasi(self):
        if not self.isVisible():
            return
        self._tick += 1
        for aw in self._awan:
            aw[0] += aw[3]
            if aw[0] > 1.15:
                aw[0] = -0.2
        for m in self._mobil:
            m["x"] += m["arah"] * m["kecepatan"]
            if m["x"] > 1.08:
                m["x"] = -0.08
            elif m["x"] < -0.08:
                m["x"] = 1.08
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        langit = QLinearGradient(0, 0, 0, h)
        if self.gelap:
            langit.setColorAt(0.0, QColor(12, 18, 44, 215))
            langit.setColorAt(0.55, QColor(28, 34, 72, 195))
            langit.setColorAt(1.0, QColor(58, 36, 78, 200))
        else:
            langit.setColorAt(0.0, QColor(110, 192, 255, 205))
            langit.setColorAt(0.6, QColor(186, 232, 255, 190))
            langit.setColorAt(1.0, QColor(254, 235, 196, 195))
        p.fillRect(0, 0, w, h, QBrush(langit))

        if self.gelap:
            for bx, by, fase in self._bintang:
                kedip = 0.45 + 0.55 * math.sin((self._tick + fase) * 0.25)
                alpha = int(70 + 165 * kedip)
                p.fillRect(int(bx * w), int(by * h * 0.55), 3, 3, QColor(255, 250, 215, alpha))
            p.fillRect(int(w * 0.80), int(h * 0.12), 18, 18, QColor(254, 249, 195, 220))
            p.fillRect(int(w * 0.80) + 5, int(h * 0.12) + 3, 14, 14, QColor(24, 30, 64, 210))
        else:
            p.fillRect(int(w * 0.80), int(h * 0.12), 24, 24, QColor(253, 224, 71, 225))
            p.fillRect(int(w * 0.80) + 4, int(h * 0.12) + 4, 16, 16, QColor(254, 240, 138, 235))

        for ax, ay, aw_lebar, _ in self._awan:
            cx = int(ax * w)
            cy = int(ay * h)
            warna_awan = QColor(148, 163, 184, 95) if self.gelap else QColor(255, 255, 255, 175)
            p.fillRect(cx, cy, int(aw_lebar), 10, warna_awan)
            p.fillRect(cx + 10, cy - 7, int(aw_lebar * 0.6), 8, warna_awan)

        jalan_y = int(h * 0.85)
        gedung_warna = QColor(22, 27, 54, 225) if self.gelap else QColor(115, 145, 185, 185)
        jendela_nyala = QColor(253, 224, 71, 215) if self.gelap else QColor(255, 255, 255, 145)
        jendela_mati = QColor(45, 55, 92, 160) if self.gelap else QColor(85, 115, 155, 135)

        idx_jendela = 0
        for gx_f, gw_f, gh_f, g_idx in self._gedung:
            gx = int(gx_f * w)
            gw = max(24, int(gw_f * w))
            gh = max(40, int(gh_f * h))
            gy = jalan_y - gh

            p.fillRect(gx, gy, gw, gh, gedung_warna)
            p.fillRect(gx + 3, gy - 4, gw - 6, 4, gedung_warna)

            cols = max(2, (gw - 10) // 11)
            rows = max(2, (gh - 12) // 14)
            for r in range(rows):
                for c in range(cols):
                    nyala_dasar = self._lampu_jendela[(idx_jendela + g_idx * 7) % len(self._lampu_jendela)]
                    idx_jendela += 1
                    if self.gelap and nyala_dasar and ((self._tick // 18 + idx_jendela) % 19 == 0):
                        nyala_dasar = False
                    wx = gx + 6 + c * 11
                    wy = gy + 7 + r * 14
                    if wx + 5 < gx + gw - 3 and wy + 7 < jalan_y - 4:
                        p.fillRect(wx, wy, 5, 7, jendela_nyala if nyala_dasar else jendela_mati)

        jalan_warna = QColor(26, 30, 46, 235) if self.gelap else QColor(71, 85, 105, 215)
        p.fillRect(0, jalan_y, w, h - jalan_y, jalan_warna)

        garis_tengah = int(jalan_y + (h - jalan_y) * 0.48)
        offset_marka = (self._tick * 4) % 36
        for mx in range(-36 + offset_marka, w + 36, 36):
            p.fillRect(mx, garis_tengah, 18, 3, QColor(248, 250, 252, 145))

        for lx in range(36, w, 130):
            p.fillRect(lx, jalan_y - 22, 3, 22, QColor(51, 65, 85, 220))
            p.fillRect(lx - 2, jalan_y - 24, 7, 3, QColor(254, 240, 138, 220) if self.gelap else QColor(226, 232, 240, 200))

        for m in self._mobil:
            mx = int(m["x"] * w)
            my = int(m["y"] * h)
            p.fillRect(mx, my, 18, 7, QColor(m["warna"]))
            p.fillRect(mx + 4, my - 4, 10, 4, QColor(226, 232, 240, 210))
            p.fillRect(mx + 2, my + 7, 4, 2, QColor(15, 23, 42, 240))
            p.fillRect(mx + 12, my + 7, 4, 2, QColor(15, 23, 42, 240))
            if m["arah"] > 0:
                p.fillRect(mx + 18, my + 2, 4, 3, QColor(254, 249, 195, 230))
            else:
                p.fillRect(mx - 4, my + 2, 4, 3, QColor(254, 249, 195, 230))

        p.end()


class LiquidGlassWindow(QWidget):
    def __init__(self, lebar: int, tinggi: int, aksen_border: str = "rgba(255, 255, 255, 130)"):
        super().__init__()
        self._aksen_border = aksen_border
        self.chat = None
        self._drag_pos: QPoint | None = None
        self._cfg = _muat_config()
        self._gelap_aktif = _pakai_mode_gelap(self._cfg.get("mode_tampilan", "ikuti_waktu"))
        self._tema_aktif = self._cfg.get("tema", "liquid_glass")

        self._timer_blur = QTimer(self)
        self._timer_blur.setSingleShot(True)
        self._timer_blur.setInterval(50)
        self._timer_blur.timeout.connect(self._pasang_blur)

        self._timer_mode = QTimer(self)
        self._timer_mode.setInterval(15000)
        self._timer_mode.timeout.connect(lambda: self._sinkron_tampilan(animasi_wave=True))
        self._timer_mode.start()

        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(lebar, tinggi)

        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen.width() - lebar) // 2,
            (screen.height() - tinggi) // 2
        )

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)

        self.card = QWidget()
        self.card.setObjectName("GlassCard")

        self.pixel_bg = KotaPixelCanvas(self.card)
        self.pixel_bg.setGeometry(self.card.rect())
        self.pixel_bg.setVisible(self._tema_aktif == "kota_pixel")
        self.pixel_bg.atur_gelap(self._gelap_aktif)

        self.wave_transition = PixelFadeWaveTransition(self.card)
        self.wave_transition.setGeometry(self.card.rect())
        self.wave_transition.selesai_transisi.connect(self._selesai_wave)

        self._gaya = _buat_stylesheet(self._gelap_aktif, self._tema_aktif)
        self._terapkan_gaya_kartu()

        outer_layout.addWidget(self.card)

    def _selesai_wave(self):
        if self.chat:
            self.chat.atur_tampilan(self._gelap_aktif, self._tema_aktif, animasi=True)
        if hasattr(self, "drawer_menu") and self.drawer_menu.isVisible():
            self.drawer_menu.raise_()

    def _penuh(self) -> bool:
        return self.isMaximized() or self.isFullScreen()

    def _terapkan_gaya_kartu(self):
        radius_str = "0px" if self._penuh() else "22px"
        style = self._gaya.replace("border-radius: 22px", f"border-radius: {radius_str}")
        self.card.setStyleSheet(style)

    def _sinkron_tampilan(self, animasi_wave: bool = False):
        mode = self._cfg.get("mode_tampilan", "ikuti_waktu")
        tema = self._cfg.get("tema", "liquid_glass")
        gelap_baru = _pakai_mode_gelap(mode)
        berubah = (gelap_baru != self._gelap_aktif) or (tema != self._tema_aktif)

        pixmap_lama = None
        if berubah and animasi_wave and self.isVisible() and self.card.width() > 0 and self.card.height() > 0:
            self.wave_transition.hide()
            pixmap_lama = self.card.grab()

        self._gelap_aktif = gelap_baru
        self._tema_aktif = tema

        self.pixel_bg.atur_gelap(self._gelap_aktif)
        self.pixel_bg.setVisible(self._tema_aktif == "kota_pixel")
        if self.pixel_bg.isVisible():
            self.pixel_bg.setGeometry(self.card.rect())
            self.pixel_bg.lower()

        if hasattr(self, "menu_garis_tiga"):
            self.menu_garis_tiga.atur_gelap(self._gelap_aktif)
        if hasattr(self, "drawer_menu"):
            self.drawer_menu.atur_gelap(self._gelap_aktif)

        if berubah:
            self._gaya = _buat_stylesheet(self._gelap_aktif, self._tema_aktif)
            self._terapkan_gaya_kartu()
            if pixmap_lama is not None and not pixmap_lama.isNull():
                self.card.repaint()
                pixmap_baru = self.card.grab()
                self.wave_transition.mulai(pixmap_lama, pixmap_baru, self._gelap_aktif)
            elif self.chat:
                self.chat.atur_tampilan(self._gelap_aktif, self._tema_aktif, animasi=False)

    def atur_mode_dan_tema(self, mode_tampilan: str | None = None, tema: str | None = None):
        if mode_tampilan is not None:
            self._cfg["mode_tampilan"] = mode_tampilan
        if tema is not None:
            self._cfg["tema"] = tema
        _simpan_config(self._cfg)
        self._sinkron_tampilan(animasi_wave=True)

    def _pasang_blur(self):
        if QApplication.platformName() != "xcb":
            return
        skala = self.devicePixelRatioF()
        w_px = max(1, round(self.width() * skala))
        h_px = max(1, round(self.height() * skala))
        r_px = 0 if self._penuh() else round(RADIUS * skala)
        area = _area_blur_bulat(w_px, h_px, r_px)
        if area:
            _set_blur_x11(int(self.winId()), area)

    def showEvent(self, event):
        super().showEvent(event)
        self._sinkron_tampilan(animasi_wave=False)
        self._pasang_blur()
        QTimer.singleShot(100, self._pasang_blur)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "pixel_bg"):
            self.pixel_bg.setGeometry(self.card.rect())
            self.pixel_bg.lower()
        if hasattr(self, "wave_transition"):
            self.wave_transition.setGeometry(self.card.rect())
        if hasattr(self, "drawer_menu") and hasattr(self, "menu_garis_tiga"):
            pos = self.menu_garis_tiga.mapTo(self.card, QPoint(self.menu_garis_tiga.width() - self.drawer_menu.width(), self.menu_garis_tiga.height() + 6))
            self.drawer_menu.move(pos)
            if self.drawer_menu.isVisible():
                self.drawer_menu.raise_()
        self._pasang_blur()
        self._timer_blur.start()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._terapkan_gaya_kartu()
            self._pasang_blur()
            self._timer_blur.start()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if hasattr(self, "drawer_menu") and self.drawer_menu.isVisible():
                self.drawer_menu.hide()
                if hasattr(self, "menu_garis_tiga"):
                    self.menu_garis_tiga.atur_terbuka(False)
            handle = self.windowHandle()
            if handle and handle.startSystemMove():
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        event.accept()


class WorkerAI(QThread):
    selesai = pyqtSignal(str)

    def __init__(self, fungsi_kirim, pesan: str):
        super().__init__()
        self.fungsi_kirim = fungsi_kirim
        self.pesan = pesan

    def run(self):
        balasan = self.fungsi_kirim(self.pesan)
        self.selesai.emit(balasan)


class WorkerSTT(QThread):
    hasil_suara = pyqtSignal(str)

    def run(self):
        teks = dengarkan_mic(durasi_detik=5)
        self.hasil_suara.emit(teks)


def tampilkan_popup(judul: str, isi_teks: str, mode_error: bool = False):
    app = _buat_app()
    aksen = "rgba(243, 139, 168, 190)" if mode_error else "rgba(166, 227, 255, 160)"
    win = LiquidGlassWindow(640, 410, aksen)

    box = QVBoxLayout(win.card)
    box.setContentsMargins(20, 16, 20, 18)
    box.setSpacing(10)

    header_row = QHBoxLayout()
    warna_teks = "#ff9bb3" if mode_error else "#a6e3ff"
    header = QLabel(judul)
    header.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {warna_teks};")
    header_row.addWidget(header)
    box.addLayout(header_row)

    area = QTextEdit()
    area.setReadOnly(True)
    area.setPlainText(isi_teks)
    box.addWidget(area)

    btn_row = QHBoxLayout()
    match_cmd = (
        re.search(r"(?:^|`)\s*((?:sudo|yay|paru|pacman) [^`\n]+)", isi_teks, re.M)
        or re.search(r"`([^`]+)`", isi_teks)
    )
    if match_cmd:
        cmd_saran = match_cmd.group(1)
        copy_btn = QPushButton(f"Salin: {cmd_saran[:32]}...")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(cmd_saran))
        btn_row.addWidget(copy_btn)

    close_btn = QPushButton("Tutup (Esc)")
    close_btn.clicked.connect(app.quit)
    btn_row.addWidget(close_btn)
    box.addLayout(btn_row)

    win.keyPressEvent = lambda e: app.quit() if e.key() == Qt.Key.Key_Escape else None
    win.show()
    app.exec()


def _aktifkan_auto_reload(win):
    """Restart otomatis kalau kode .py berubah dan sintaksnya benar."""
    base_dir = Path(__file__).resolve().parent.parent
    plugin_dir = base_dir / "plugins"
    plugin_dir.mkdir(exist_ok=True)

    def daftar_py():
        return list(base_dir.glob("*.py")) + list(base_dir.glob("core/*.py")) + list(base_dir.glob("ui/*.py")) + list(plugin_dir.glob("*.py"))

    def potret():
        hasil = {}
        for f in daftar_py():
            try:
                hasil[str(f)] = f.stat().st_mtime_ns
            except OSError:
                pass
        return hasil

    awal = potret()
    watcher = QFileSystemWatcher(win)
    watcher.addPaths([str(base_dir), str(base_dir / "core"), str(base_dir / "ui"), str(plugin_dir)] + list(awal))

    timer = QTimer(win)
    timer.setSingleShot(True)
    timer.setInterval(600)

    def _lakukan_restart():
        if potret() == awal:
            return
        if win.sedang_sibuk():  # tunggu balasan AI atau rekaman selesai
            timer.start()
            return
        for f in daftar_py():
            try:
                compile(f.read_bytes(), str(f), "exec")
            except (OSError, SyntaxError, ValueError) as e:
                win.chat.tambah(f"Reload ditunda, {f.name} bermasalah: {e}", "error")
                return
        win.chat.simpan()
        win.server_tunggal.close()  # agar proses baru tidak menyangka Oryn masih jalan
        hentikan_suara()
        os.execv(sys.executable, [sys.executable] + sys.argv)

    timer.timeout.connect(_lakukan_restart)

    def _saat_berubah(path: str):
        for f in daftar_py():
            if str(f) not in watcher.files():
                watcher.addPath(str(f))
        timer.start()

    watcher.fileChanged.connect(_saat_berubah)
    watcher.directoryChanged.connect(_saat_berubah)
    win._file_watcher = watcher


def jalankan_chat_overlay(fungsi_kirim):
    app = _buat_app()
    win = LiquidGlassWindow(740, 480, "rgba(166, 227, 255, 160)")
    _aktifkan_auto_reload(win)

    box = QVBoxLayout(win.card)
    box.setContentsMargins(18, 14, 18, 16)
    box.setSpacing(10)

    top_bar = QHBoxLayout()
    top_bar.setSpacing(8)

    lampu = QHBoxLayout()
    lampu.setSpacing(8)

    def tombol_lampu(warna: str, simbol: str, tip: str, aksi):
        tombol = QPushButton()
        tombol.setFixedSize(14, 14)
        tombol.setToolTip(tip)
        tombol.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        tombol.setStyleSheet(f"""
            QPushButton {{
                background-color: {warna};
                color: transparent;
                border: none;
                border-radius: 7px;
                padding: 0;
                min-width: 14px;
                max-width: 14px;
                min-height: 14px;
                max-height: 14px;
                font-size: 11px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {warna};
                color: rgba(0, 0, 0, 170);
            }}
        """)
        tombol.setText(simbol)
        tombol.clicked.connect(aksi)
        lampu.addWidget(tombol)

    def keluar():
        hentikan_suara()
        app.quit()

    def tutup():
        hentikan_suara()
        win.aksi_tutup()

    win.aksi_tutup = keluar  # diganti setelah tray terpasang
    tombol_lampu("#ff5f57", "×", "Tutup", tutup)
    tombol_lampu("#febc2e", "−", "Kecilkan", win.showMinimized)
    tombol_lampu("#28c840", "+", "Perbesar", lambda: win.showNormal() if win.isMaximized() else win.showMaximized())
    top_bar.addLayout(lampu)
    top_bar.addSpacing(8)

    title = QLabel("Oryn")
    title.setStyleSheet("font-size: 15px; font-weight: bold;")
    top_bar.addWidget(title)

    # Tombol menu di pojok kanan atas, jauh dari tombol tutup/kecilkan/perbesar
    btn_garis_tiga = TombolGarisTiga()
    btn_garis_tiga.atur_gelap(win._gelap_aktif)
    top_bar.addStretch()
    top_bar.addWidget(btn_garis_tiga)

    cfg_awal = _muat_config()
    state = {
        "worker": None,
        "stt_worker": None,
        "tts_aktif": bool(cfg_awal.get("tts_aktif", True)),
        "mode_tampilan": cfg_awal.get("mode_tampilan", "ikuti_waktu"),
        "tema": cfg_awal.get("tema", "liquid_glass"),
    }

    urutan_mode = [
        ("terang", "Terang"),
        ("gelap", "Gelap"),
        ("ikuti_sistem", "Sistem"),
        ("ikuti_waktu", "Waktu"),
    ]
    daftar_tema = [
        ("liquid_glass", "Liquid Glass"),
        ("kota_pixel", "Kota Pixel Hidup"),
    ]

    def nama_mode(kode: str) -> str:
        for k, nama in urutan_mode:
            if k == kode:
                return nama
        return "Waktu"

    def nama_tema(kode: str) -> str:
        for k, nama in daftar_tema:
            if k == kode:
                return nama
        return "Liquid Glass"

    item_mode = ItemMenuLucu("mode", "Mode Tampilan", f"Aktif: {nama_mode(state['mode_tampilan'])}")
    item_theme = ItemMenuLucu("theme", "Theme", f"Aktif: {nama_tema(state['tema'])}")
    item_suara = ItemMenuLucu("suara", "Suara AI", "Aktif" if state["tts_aktif"] else "Mati")

    item_vokal = ItemMenuLucu("suara", "select voice and API key", SUARA[suara_terpilih()])
    item_vokal.atur_gelap(win._gelap_aktif)
    item_mode.atur_gelap(win._gelap_aktif)
    item_theme.atur_gelap(win._gelap_aktif)
    item_suara.atur_gelap(win._gelap_aktif)

    drawer = MenuDrawerVertikal(item_mode, item_theme, item_suara, item_vokal, win.card)
    drawer.atur_gelap(win._gelap_aktif)

    win.menu_garis_tiga = btn_garis_tiga
    win.drawer_menu = drawer

    def toggle_drawer():
        buka_baru = not drawer.isVisible()
        btn_garis_tiga.atur_terbuka(buka_baru)
        if buka_baru:
            pos = btn_garis_tiga.mapTo(win.card, QPoint(btn_garis_tiga.width() - drawer.width(), btn_garis_tiga.height() + 6))
            drawer.move(pos)
            drawer.atur_gelap(win._gelap_aktif)
            drawer.raise_()
            drawer.show()
        else:
            drawer.hide()

    btn_garis_tiga.clicked.connect(toggle_drawer)

    def siklus_mode():
        kunci = [k for k, _ in urutan_mode]
        idx = kunci.index(state["mode_tampilan"]) if state["mode_tampilan"] in kunci else 3
        mode_baru = kunci[(idx + 1) % len(kunci)]
        state["mode_tampilan"] = mode_baru
        item_mode.set_teks("Mode Tampilan", f"Aktif: {nama_mode(mode_baru)}")
        win.atur_mode_dan_tema(mode_tampilan=mode_baru)

    def siklus_tema():
        kunci = [k for k, _ in daftar_tema]
        idx = kunci.index(state["tema"]) if state["tema"] in kunci else 0
        tema_baru = kunci[(idx + 1) % len(kunci)]
        state["tema"] = tema_baru
        item_theme.set_teks("Theme", f"Aktif: {nama_tema(tema_baru)}")
        win.atur_mode_dan_tema(tema=tema_baru)

    def toggle_tts():
        state["tts_aktif"] = not state["tts_aktif"]
        cfg_simpan = _muat_config()
        cfg_simpan["tts_aktif"] = state["tts_aktif"]
        _simpan_config(cfg_simpan)
        item_suara.set_teks("Suara AI", "Aktif" if state["tts_aktif"] else "Mati")
        if not state["tts_aktif"]:
            hentikan_suara()

    def pakai_suara(kode: str):
        cfg_simpan = _muat_config()
        cfg_simpan["suara"] = kode
        _simpan_config(cfg_simpan)
        tanpa_key = kode == "karakter" and not kunci_fish()
        item_vokal.set_teks("select voice and API key", "Karakter: belum ada key" if tanpa_key else SUARA[kode])
        hentikan_suara()
        if state["tts_aktif"]:
            bicara_tts("Halo, begini suaraku.")

    def gaya_popup() -> str:
        """Warna daftar suara dan dialog, senada dengan kartu menu."""
        if win._gelap_aktif:
            latar, teks, garis = "#1a1f32", "#ffffff", "rgba(255, 255, 255, 55)"
            sorot, aktif, isian = "#2a3048", "#86efac", "#101423"
        else:
            latar, teks, garis = "#f8fafc", "#0f172a", "rgba(15, 23, 42, 45)"
            sorot, aktif, isian = "#e2e8f0", "#047857", "#ffffff"
        return f"""
            QMenu {{ background: {latar}; border: 1px solid {garis}; border-radius: 13px; padding: 6px; }}
            QMenu::item {{ color: {teks}; padding: 8px 12px; border-radius: 8px; font-size: 12px; }}
            QMenu::item:selected {{ background: {sorot}; }}
            QMenu::item:checked {{ color: {aktif}; font-weight: bold; }}
            QMenu::indicator {{ width: 0; height: 0; }}
            QMenu::separator {{ height: 1px; background: {garis}; margin: 5px 8px; }}
            QInputDialog {{ background: {latar}; }}
            QLabel {{ color: {teks}; font-size: 13px; }}
            QLineEdit {{ background: {isian}; color: {teks}; border: 1px solid {garis}; border-radius: 10px; padding: 7px 10px; }}
            QPushButton {{ background: {sorot}; color: {teks}; border: 1px solid {garis}; border-radius: 10px; padding: 6px 16px; }}
            QPushButton:hover, QPushButton:default {{ border-color: {aktif}; }}
        """

    def isi_fish(nama: str, judul: str, label: str, sandi: bool, awal: str = ""):
        gema = QLineEdit.EchoMode.Password if sandi else QLineEdit.EchoMode.Normal
        dialog = QInputDialog(win)
        dialog.setWindowTitle(judul)
        dialog.setLabelText(label)
        dialog.setTextEchoMode(gema)
        dialog.setTextValue(awal)
        dialog.setOkButtonText("Simpan")
        dialog.setCancelButtonText("Batal")
        dialog.setStyleSheet(gaya_popup())
        dialog.resize(340, dialog.sizeHint().height())
        ok = dialog.exec()
        teks = dialog.textValue().strip()
        if not ok or not teks:
            return
        try:
            simpan_fish(**{nama: teks})
        except OSError as e:
            chat.tambah(f"Gagal menyimpan: {e}", "error")
            return
        pakai_suara("karakter")

    def menu_suara():
        menu = QMenu(win)
        # tanpa ini sudut membulatnya tetap terlihat kotak
        menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        menu.setStyleSheet(gaya_popup())
        menu.setFixedWidth(item_vokal.width())
        for kode, nama in SUARA.items():
            aksi = menu.addAction(("●  " if kode == suara_terpilih() else "○  ") + nama)
            aksi.setCheckable(True)
            aksi.setChecked(kode == suara_terpilih())
            aksi.triggered.connect(lambda _=False, k=kode: pakai_suara(k))
        menu.addSeparator()
        menu.addAction("API key Fish Audio...").triggered.connect(
            lambda: isi_fish("api_key", "API key Fish Audio", "Tempel API key:", True))
        menu.addAction("Ganti ID suara...").triggered.connect(
            lambda: isi_fish("voice_id", "ID model suara", "ID model dari Fish Audio:", False, id_suara_fish()))
        api_key.tambah_menu(menu, win, gaya_popup, chat.tambah)
        menu.exec(item_vokal.mapToGlobal(QPoint(0, item_vokal.height() + 10)))

    item_vokal.diklik.connect(menu_suara)
    item_mode.diklik.connect(siklus_mode)
    item_theme.diklik.connect(siklus_tema)
    item_suara.diklik.connect(toggle_tts)

    box.addLayout(top_bar)

    chat = AreaChat(win._gelap_aktif, win._tema_aktif)
    win.chat = chat
    box.addWidget(chat)

    input_row = QHBoxLayout()
    input_row.setSpacing(8)
    entry = QLineEdit()
    entry.setPlaceholderText("Tulis perintah...")

    mic_btn = QPushButton("Mic")
    mic_btn.setObjectName("TombolAksi")
    mic_btn.setFixedWidth(64)
    mic_btn.setToolTip("Bicara selama 5 detik (Speech-to-Text)")

    send_btn = QPushButton("Kirim")
    send_btn.setObjectName("TombolKirim")

    input_row.addWidget(entry)
    input_row.addWidget(mic_btn)
    input_row.addWidget(send_btn)
    box.addLayout(input_row)

    def sedang_sibuk() -> bool:
        return any(w is not None and w.isRunning() for w in (state["worker"], state["stt_worker"]))

    win.sedang_sibuk = sedang_sibuk

    def terima_balasan(teks: str):
        chat.mikir(False)
        chat.tambah(teks, "ai")
        if state["tts_aktif"]:
            bicara_tts(teks)
        entry.setEnabled(True)
        send_btn.setEnabled(True)
        mic_btn.setEnabled(True)
        entry.setFocus()

    def kirim_pesan(teks_custom: str = None):
        teks = teks_custom if teks_custom is not None else entry.text().strip()
        if not teks or not entry.isEnabled():
            return
        if teks.lower() in ["exit", "quit", "keluar", "tutup"]:
            hentikan_suara()
            app.quit()
            return

        chat.tambah(teks, "user")
        entry.clear()
        entry.setEnabled(False)
        send_btn.setEnabled(False)
        mic_btn.setEnabled(False)

        worker = WorkerAI(fungsi_kirim, teks)
        worker.selesai.connect(terima_balasan)
        state["worker"] = worker
        chat.mikir(True)
        worker.start()

    def mulai_rekam_suara():
        if not mic_btn.isEnabled():
            return
        hentikan_suara()
        mic_btn.setText("...")
        mic_btn.setEnabled(False)
        entry.setPlaceholderText("Mendengarkan selama 5 detik... Silakan bicara!")

        def selesai_rekam(teks_suara: str):
            mic_btn.setText("Mic")
            mic_btn.setEnabled(True)
            entry.setPlaceholderText("Tulis perintah...")
            if teks_suara.startswith("[Error Mic:"):
                chat.tambah(teks_suara, "error")
            elif teks_suara:
                kirim_pesan(teks_suara)
            else:
                chat.tambah("Suara tidak terdengar jelas, coba ulangi.", "error")

        stt = WorkerSTT()
        stt.hasil_suara.connect(selesai_rekam)
        state["stt_worker"] = stt
        stt.start()

    entry.returnPressed.connect(lambda: kirim_pesan())
    send_btn.clicked.connect(lambda: kirim_pesan())
    mic_btn.clicked.connect(mulai_rekam_suara)
    win.keyPressEvent = lambda e: tutup() if e.key() == Qt.Key.Key_Escape else None
    win.aksi_tutup = pasang_tray(app, win, entry.setFocus, keluar)

    from ui import reaksi
    reaksi.pasang(win, box, lambda t: bicara_tts(t) if state["tts_aktif"] else None)
    win.show()
    entry.setFocus()
    app.exec()
