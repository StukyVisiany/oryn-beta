"""7 slot API key AI. Kalau satu habis atau ditolak, pindah ke slot berikutnya."""
import functools
import json
import os
import re
from pathlib import Path

BERKAS = Path.home() / ".config" / "oryn" / "kunci.json"
JUMLAH = 7
TOOLS = []  # bukan tool untuk AI; dipakai llm.py dan menu

# nama: (label, model bawaan, base_url bawaan)
PENYEDIA = {
    "gemini": ("Google Gemini", "gemini-3.5-flash-lite", ""),
    "claude": ("Anthropic Claude", "claude-haiku-5-5", "https://api.anthropic.com/v1"),
    "deepseek": ("DeepSeek", "deepseek-flash", "https://api.deepseek.com"),
    "opencode": ("OpenCode Zen", "big-pickle", "https://opencode.ai/inference/openai/v1"),
    "openai": ("OpenAI", "", "https://api.openai.com/v1"),
    "openrouter": ("OpenRouter", "", "https://openrouter.ai/api/v1"),
    "lokal": ("Lokal (Ollama / llama.cpp)", "llama3.2:3b", "http://localhost:11434/v1"),
    "lain": ("Lainnya (format OpenAI)", "", ""),
}

# Hanya galat kuota, key, atau server yang membuat pindah slot
HABIS = re.compile(r"^(HTTP )?(401|402|403|429|503|529)\b|API_KEY_INVALID|API key not valid")


def muat() -> dict:
    try:
        data = json.loads(BERKAS.read_text(encoding="utf-8"))
        slot = list(data["slot"])
        aktif = int(data.get("aktif", 0)) % JUMLAH
    except (OSError, ValueError, KeyError, TypeError):
        slot, aktif = [], 0
    return {"slot": (slot + [None] * JUMLAH)[:JUMLAH], "aktif": aktif}


def simpan(data: dict):
    BERKAS.parent.mkdir(parents=True, exist_ok=True)
    sementara = BERKAS.with_suffix(".tmp")
    sementara.touch(mode=0o600)
    sementara.chmod(0o600)  # key hanya bisa dibaca pemiliknya
    sementara.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(sementara, BERKAS)


def ada_isi() -> bool:
    return any(muat()["slot"])


def _boleh_pindah(e: Exception) -> bool:
    jenis = type(e).__name__
    return bool(HABIS.search(str(e))) or "Connect" in jenis or "Timeout" in jenis


class ChatBergilir:
    def __init__(self, tools, sistem):
        self.sistem = sistem
        self.pakai_tool = False
        self.tools = [self._catat(f) for f in tools]
        self.dalam, self.tanda = None, None
        self.riwayat = []  # (tanya, jawab), dibawa saat ganti slot

    def _catat(self, fungsi):
        @functools.wraps(fungsi)
        def bungkus(*a, **k):
            self.pakai_tool = True
            return fungsi(*a, **k)
        return bungkus

    def _kirim_ke(self, s, pesan, gambar):
        from core import llm
        if s != self.tanda:
            cfg = dict(s)
            self.dalam = llm.buat_chat(self.tools, self.sistem, cfg)
            self.tanda, baru = s, True
        else:
            baru = False
        if baru and self.riwayat:
            lama = "\n".join(f"User: {t}\nKamu: {j}" for t, j in self.riwayat)
            pesan = f"Percakapan sebelumnya:\n{lama}\n\nPesan sekarang: {pesan}"
        return self.dalam.send(pesan, gambar)

    def send(self, pesan, gambar=None) -> str:
        data = muat()
        urutan = [(data["aktif"] + n) % JUMLAH for n in range(JUMLAH)]
        gagal = []
        for i in [i for i in urutan if data["slot"][i]]:
            self.pakai_tool = False
            try:
                jawab = self._kirim_ke(data["slot"][i], pesan, gambar)
            except Exception as e:
                self.dalam, self.tanda = None, None
                if not _boleh_pindah(e):
                    raise
                gagal.append(f"API {i + 1}: {str(e)[:120]}")
                if self.pakai_tool:  # jangan ulangi aksi yang mungkin sudah terjadi
                    self._geser(i)
                    return (f"API {i + 1} gagal di tengah aksi. Cek dulu hasilnya. "
                            "Pesan berikutnya memakai API lain.")
                continue
            self.riwayat = (self.riwayat + [(pesan, jawab)])[-6:]
            if gagal:
                self._aktifkan(i)
                jawab = f"(pindah ke API {i + 1})\n{jawab}"
            return jawab
        raise RuntimeError("Semua API gagal. " + " | ".join(gagal))

    @staticmethod
    def _aktifkan(i):
        data = muat()
        data["aktif"] = i
        simpan(data)

    def _geser(self, gagal):
        data = muat()
        for n in range(1, JUMLAH):
            i = (gagal + n) % JUMLAH
            if data["slot"][i]:
                return self._aktifkan(i)


def gaya_dialog(gelap: bool) -> str:
    latar, isian, teks, redup, garis, aksen, di_aksen = (
        ("#161b2d", "#0f1322", "#f1f5f9", "#94a3b8", "#343c58", "#86efac", "#06210f") if gelap else
        ("#f8fafc", "#ffffff", "#0f172a", "#475569", "#cbd5e1", "#047857", "#ffffff"))
    return f"""
    QDialog {{ background: {latar}; }}
    QLabel, QCheckBox {{ color: {teks}; font-size: 13px; }}
    QLabel#redup {{ color: {redup}; font-size: 12px; }}
    QLabel#galat {{ color: #f87171; font-size: 12px; }}
    QLineEdit, QComboBox {{ background: {isian}; color: {teks}; border: 1px solid {garis};
                            border-radius: 8px; padding: 0 10px; min-height: 34px; }}
    QLineEdit:focus, QComboBox:focus {{ border-color: {aksen}; }}
    QComboBox QAbstractItemView {{ background: {isian}; color: {teks};
                                   selection-background-color: {garis}; }}
    QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {redup};
                            border-radius: 4px; background: {isian}; }}
    QCheckBox::indicator:checked {{ background: {aksen}; border-color: {aksen}; }}
    QPushButton {{ background: transparent; color: {teks}; border: 1px solid {garis};
                   border-radius: 8px; padding: 0 14px; min-height: 32px; }}
    QPushButton:hover {{ border-color: {aksen}; }}
    QPushButton#utama {{ background: {aksen}; color: {di_aksen}; border: none; font-weight: bold; }}
    QPushButton#hapus {{ color: #f87171; border: none; padding: 0 4px; }}
    """


def dialog_slot(i, induk, gaya, lapor):
    from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel,
                                 QLineEdit, QPushButton, QVBoxLayout)
    isi = muat()["slot"][i] or {}
    d = QDialog(induk)
    d.setWindowTitle(f"API {i + 1}")
    d.setStyleSheet(gaya_dialog("#1a1f32" in gaya))  # ikut mode terang/gelap menu
    d.setMinimumWidth(380)
    box = QVBoxLayout(d)
    box.setContentsMargins(18, 16, 18, 16)
    box.setSpacing(5)

    def label(teks, nama="redup"):
        l = QLabel(teks)
        l.setObjectName(nama)
        return l

    pilih, kunci, model, alamat = QComboBox(), QLineEdit(), QLineEdit(), QLineEdit()
    for nama, (judul, _, _) in PENYEDIA.items():
        pilih.addItem(judul, nama)
    kunci.setEchoMode(QLineEdit.EchoMode.Password)
    kunci.setPlaceholderText("Tempel API key di sini")
    model.setPlaceholderText("Nama model dari penyedia")
    alamat.setPlaceholderText("contoh: https://server/v1")

    lihat = QPushButton("Lihat")
    lihat.setCheckable(True)
    lihat.setAutoDefault(False)

    def buka_tutup(buka):
        kunci.setEchoMode(QLineEdit.EchoMode.Normal if buka else QLineEdit.EchoMode.Password)
        lihat.setText("Tutup" if buka else "Lihat")

    lihat.toggled.connect(buka_tutup)
    baris_kunci = QHBoxLayout()
    baris_kunci.addWidget(kunci)
    baris_kunci.addWidget(lihat)
    label_alamat = label("Alamat server")

    box.addWidget(label("Penyedia"))
    box.addWidget(pilih)
    box.addSpacing(6)
    box.addWidget(label("API key"))
    box.addLayout(baris_kunci)
    box.addSpacing(6)
    box.addWidget(label("Model"))
    box.addWidget(model)
    box.addSpacing(6)
    box.addWidget(label_alamat)
    box.addWidget(alamat)

    def ganti_penyedia():
        nama = pilih.currentData()
        _, m, u = PENYEDIA[nama]
        model.setText(m)
        alamat.setText(u)
        perlu = nama in ("lokal", "lain")  # penyedia lain sudah punya alamat tetap
        label_alamat.setVisible(perlu)
        alamat.setVisible(perlu)
        d.adjustSize()

    pilih.currentIndexChanged.connect(ganti_penyedia)
    pilih.setCurrentIndex(max(0, pilih.findData(isi.get("penyedia", "gemini"))))
    ganti_penyedia()
    if isi:
        kunci.setText(isi.get("api_key", ""))
        model.setText(isi.get("model", ""))
        alamat.setText(isi.get("base_url", ""))

    sekarang = QCheckBox("Langsung pakai slot ini")
    sekarang.setChecked(True)
    galat = label("", "galat")
    galat.hide()
    box.addSpacing(8)
    box.addWidget(sekarang)
    box.addWidget(galat)
    box.addSpacing(8)

    hapus, batal, ok = QPushButton("Kosongkan slot"), QPushButton("Batal"), QPushButton("Simpan")
    hapus.setObjectName("hapus")
    ok.setObjectName("utama")
    hapus.setVisible(bool(isi))
    bawah = QHBoxLayout()
    bawah.addWidget(hapus)
    bawah.addStretch()
    bawah.addWidget(batal)
    bawah.addWidget(ok)
    box.addLayout(bawah)
    for t in (hapus, batal):
        t.setAutoDefault(False)
    ok.setDefault(True)

    def tulis(slot):
        data = muat()
        data["slot"][i] = slot
        if slot and sekarang.isChecked():
            data["aktif"] = i
        try:
            simpan(data)
        except OSError as e:
            return salah(f"Gagal menyimpan: {e}")
        d.accept()

    def salah(pesan):  # dialog tetap terbuka supaya isian tidak hilang
        galat.setText(pesan)
        galat.show()
        d.adjustSize()

    def cek():
        s = {"penyedia": pilih.currentData(), "api_key": kunci.text().strip(),
             "model": model.text().strip(), "base_url": alamat.text().strip()}
        if s["penyedia"] not in ("lokal", "lain") and not s["api_key"]:
            return salah("API key belum diisi.")
        if not s["model"]:
            return salah("Model belum diisi.")
        if s["penyedia"] in ("lokal", "lain") and not s["base_url"]:
            return salah("Alamat server belum diisi.")
        tulis(s)

    ok.clicked.connect(cek)
    batal.clicked.connect(d.reject)
    hapus.clicked.connect(lambda: tulis(None))
    d.adjustSize()
    d.exec()


def tambah_menu(menu, induk, gaya, lapor):
    from PyQt6.QtCore import Qt
    sub = menu.addMenu("API key AI (7 slot)")
    sub.setWindowFlags(menu.windowFlags())
    sub.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    sub.setStyleSheet(gaya())
    data = muat()
    for i, s in enumerate(data["slot"]):
        isi = f"{s['penyedia']} - {s['model']}" if s else "kosong"
        tanda = "●" if s and i == data["aktif"] else "○"
        sub.addAction(f"{tanda}  API {i + 1}: {isi}").triggered.connect(
            lambda _=False, n=i: dialog_slot(n, induk, gaya(), lapor))
