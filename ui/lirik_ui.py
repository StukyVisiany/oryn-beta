"""Jendela lirik yang mengikuti lagu di Spotify. Lirik dari lrclib.net."""
import html
import json
import math
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from bisect import bisect_right
from pathlib import Path

from PyQt6.QtCore import Qt, QLockFile, QDir, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PyQt6.QtWidgets import QApplication, QTextEdit, QVBoxLayout, QWidget

from ui.hantu import gambar_hantu

GESER = Path.home() / ".config" / "oryn" / "lirik_geser.txt"
BARIS = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)")


KATA = re.compile(r"<(\d+):(\d+(?:\.\d+)?)>([^<]*)")


def urai(lrc: str):
    """[(waktu, teks, kata)]. kata = [(mulai, selesai, awal, akhir)] atau []."""
    hasil = []
    for b in lrc.splitlines():
        m = BARIS.match(b)
        if not m:
            continue
        waktu, isi = int(m[1]) * 60 + float(m[2]), m[3]
        teks, tanda = "", []
        for mnt, dtk, kata in KATA.findall(isi):
            t = int(mnt) * 60 + float(dtk)
            if tanda and tanda[-1][1] is None:
                tanda[-1][1] = t  # kata sebelumnya selesai di sini
            kata = kata.strip()
            if kata:
                teks += " " if teks else ""
                tanda.append([t, None, len(teks), len(teks) + len(kata)])
                teks += kata
        if tanda and tanda[-1][1] is None:
            tanda[-1][1] = tanda[-1][0] + 0.6
        hasil.append((waktu, teks or KATA.sub("", isi).strip() or "...", tanda))
    return hasil


def dari_lyricsfile(isi: str):
    """Baris dari format Lyricsfile LRCLIB. Kosong kalau tidak ada waktu per kata."""
    try:
        import yaml
        data = yaml.safe_load(isi or "") or {}
        hasil = []
        for b in data.get("lines") or []:
            kata, teks, tanda = b.get("words") or [], "", []
            for n, k in enumerate(kata):
                t = str(k["text"])
                awal = len(teks) + len(t) - len(t.lstrip())
                selesai = k.get("end_ms") or (kata[n + 1]["start_ms"] if n + 1 < len(kata)
                                              else k["start_ms"] + 600)
                tanda.append([k["start_ms"] / 1000, selesai / 1000, awal, len(teks) + len(t.rstrip())])
                teks += t
            hasil.append((b["start_ms"] / 1000, teks or str(b.get("text") or "..."), tanda))
        return hasil if any(k for _, _, k in hasil) else []
    except Exception:
        return []


def per_kata(artis: str, judul: str):
    try:
        import syncedlyrics
        lrc = syncedlyrics.search(f"{judul} {artis}", enhanced=True, providers=["Musixmatch"])
    except Exception:
        return []
    baris = urai(lrc or "")
    return baris if any(k for _, _, k in baris) else []


def ambil(artis: str, judul: str, panjang: float = 0.0):
    """(baris bertanda waktu, teks biasa). Keduanya bisa kosong."""
    q = urllib.parse.urlencode({"artist_name": artis, "track_name": judul})
    req = urllib.request.Request(f"https://lrclib.net/api/search?{q}",
                                 headers={"User-Agent": "Oryn/0.1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
    if panjang:  # utamakan versi yang durasinya paling dekat
        data.sort(key=lambda d: abs((d.get("duration") or 0) - panjang))
    for d in data:  # 1. per kata dari LRCLIB, hanya versi yang durasinya cocok
        if panjang and abs((d.get("duration") or 0) - panjang) > 3:
            continue
        baris = dari_lyricsfile(d.get("lyricsfile"))
        if baris:
            return baris, ""
    baris = per_kata(artis, judul)  # 2. Musixmatch
    if baris:
        return baris, ""
    for d in data:
        if d.get("syncedLyrics"):
            return urai(d["syncedLyrics"]), ""
    for d in data:
        if d.get("plainLyrics"):
            return [], d["plainLyrics"]
    return [], ""


def playerctl(*a) -> str:
    try:
        return subprocess.run(["playerctl", "-p", "spotify", *a], capture_output=True,
                              text=True, timeout=1).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def kata_aktif(kata, posisi: float):
    """(awal, akhir) huruf dari kata yang sedang dinyanyikan, atau None."""
    aktif = None
    for mulai, _, awal, akhir in kata:
        if posisi >= mulai:
            aktif = (awal, akhir)
    return aktif


def susun(baris, i: int, rentang) -> str:
    """HTML lirik penuh. Baris ke-i disorot; rentang = huruf yang digarisbawahi."""
    hasil = []
    for n, (_, teks, kata) in enumerate(baris):
        warna, ukuran = ("#4b5878" if n < i else "#8b9ac0"), 19  # sudah lewat lebih redup
        isi = html.escape(teks)
        if n == i:
            warna, ukuran = "#ffffff", 25
            awal, akhir = rentang or ((0, 0) if kata else (0, len(teks)))
            isi = (html.escape(teks[:awal]) + "<u>" + html.escape(teks[awal:akhir]) + "</u>"
                   + html.escape(teks[akhir:]))
        hasil.append(f'<p align="center" style="margin-top:9px;margin-bottom:9px">'
                     f'<span style="color:{warna};font-size:{ukuran}px">{isi}</span></p>')
    return "".join(hasil)


TEMA = """
#lirik { background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
         stop:0 #1d2450, stop:0.55 #111736, stop:1 #0a0e1f); }
QTextEdit { background: transparent; border: none; color: #e2e8f0;
            font-family: "Noto Sans"; font-size: 19px; font-weight: bold; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 0; }
QScrollBar::handle:vertical { background: rgba(147,213,255,70); border-radius: 4px; min-height: 40px; }
QScrollBar::handle:vertical:hover { background: rgba(147,213,255,170); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


class Hantu(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(64)
        self.main = False

    def paintEvent(self, event):
        p = QPainter(self)
        kini = time.monotonic()
        p.translate(self.width() / 2, 36 - (abs(math.sin(kini * 6)) * 8 if self.main else 0))
        p.rotate(math.sin(kini * 3) * 12 if self.main else 0)
        gambar_hantu(p, -18, -20, 3, True, kedip=kini % 3 < 0.15)


class Lirik(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Lirik Oryn")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setObjectName("lirik")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(TEMA)
        self.resize(640, 680)
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 8, 6, 14)
        self.hantu = Hantu()
        self.isi = QTextEdit(readOnly=True)
        self.isi.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for w in (self.hantu, self.isi):
            box.addWidget(w)
        try:
            self.geser_waktu = float(GESER.read_text())
        except (OSError, ValueError):
            self.geser_waktu = -0.5
        self.data = {}
        self.keadaan = (None, 0.0, 0.0, False, time.monotonic())
        self.tampilan = None  # apa yang sedang tergambar
        self.baris_kini, self.tujuan = -1, None
        self.awal = time.monotonic()
        self.setWindowOpacity(0.0)
        threading.Thread(target=self.pantau, daemon=True).start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.langkah)
        self.timer.start(50)

    def pantau(self):
        """Di thread terpisah supaya animasi tidak tersendat."""
        diambil = None
        while True:
            info = playerctl("metadata", "--format",
                             "{{artist}}\t{{title}}\t{{mpris:length}}\t{{status}}").split("\t")
            if len(info) == 4:
                lagu = (info[0], info[1])
                sebelum = time.monotonic()
                try:
                    posisi = float(playerctl("position"))
                except ValueError:
                    posisi = 0.0
                panjang = int(info[2]) / 1e6 if info[2].isdigit() else 0.0
                self.keadaan = (lagu, posisi, panjang, info[3] == "Playing", (sebelum + time.monotonic()) / 2)
                if lagu != diambil:
                    diambil = lagu
                    threading.Thread(target=self.muat, args=(lagu, panjang), daemon=True).start()
            else:
                self.keadaan = (None, 0.0, 0.0, False, time.monotonic())
            time.sleep(0.5)

    def muat(self, lagu, panjang):
        try:
            self.data[lagu] = ambil(*lagu, panjang)
        except Exception:
            self.data[lagu] = None

    def langkah(self):
        kini = time.monotonic()
        self.setWindowOpacity(min(1.0, (kini - self.awal) / 0.4))
        lagu, posisi, panjang, main, saat = self.keadaan
        self.hantu.main = main
        self.hantu.update()
        if main:
            posisi += kini - saat
        posisi += self.geser_waktu

        hasil = self.data.get(lagu) if lagu else None
        baris, i, rentang, pesan = [], -1, None, ""
        if lagu is None:
            pesan = "Spotify belum memutar apa pun"
        elif lagu not in self.data:
            pesan = "Mencari lirik..."
        elif hasil is None:
            pesan = "Gagal mengambil lirik"
        elif hasil[0]:
            baris = hasil[0]
            i = bisect_right([b[0] for b in baris], posisi) - 1
            if i >= 0 and baris[i][2]:
                rentang = kata_aktif(baris[i][2], posisi)
        elif hasil[1]:
            baris = [(0, t, []) for t in hasil[1].splitlines()]
        else:
            pesan = "Lirik lagu ini tidak ada"

        baru = (lagu, pesan, i, rentang, len(baris))
        if baru != self.tampilan:
            ganti_lagu = not self.tampilan or self.tampilan[0] != lagu
            self.tampilan = baru
            gulir = self.isi.verticalScrollBar()
            lama = 0 if ganti_lagu else gulir.value()
            self.isi.setHtml(susun(baris, i, rentang) if baris else f'<p align="center">{pesan}</p>')
            gulir.setValue(lama)
            if lagu:
                self.setWindowTitle(f"{lagu[0]} - {lagu[1]}")
            if ganti_lagu:
                self.baris_kini, self.tujuan = -1, None
            if i >= 0 and i != self.baris_kini:  # baris baru: bawa ke tengah
                self.baris_kini = i
                blok = self.isi.document().findBlockByNumber(i)
                atas = self.isi.document().documentLayout().blockBoundingRect(blok).top()
                self.tujuan = max(0, int(atas - self.isi.viewport().height() / 2))

        if self.tujuan is not None:  # gulir halus, lalu biarkan bisa digulir manual
            gulir = self.isi.verticalScrollBar()
            sisa = min(self.tujuan, gulir.maximum()) - gulir.value()
            if abs(sisa) < 4:
                gulir.setValue(gulir.value() + sisa)
                self.tujuan = None
            else:
                gulir.setValue(gulir.value() + int(sisa / 4) + (1 if sisa > 0 else -1))


if __name__ == "__main__":
    app = QApplication([sys.argv[0], "-platform", "xcb"])
    kunci = QLockFile(QDir.tempPath() + "/oryn-lirik.lock")
    if not kunci.tryLock(100):
        sys.exit(0)  # sudah terbuka
    jendela = Lirik()
    jendela.show()
    app.exec()
