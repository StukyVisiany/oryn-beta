"""Ikon tray dan satu-instance: 'oryn --gui' kedua menampilkan/menyembunyikan jendela."""
import os
import socket
from pathlib import Path

# PyQt6 sengaja diimpor di dalam fungsi supaya shortcut terasa instan
SOKET = str(Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache") / "oryn-gui.sock")


def panggil_yang_sudah_jalan(pesan: bytes = b"") -> bool:
    """True kalau Oryn sudah terbuka dan berhasil diberi tahu."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            s.connect(SOKET)
            s.sendall(pesan)
        return True
    except OSError:
        return False


def _ikon():
    """Logo aplikasi Orbit, sama dengan oryn-logo.svg (kanvas 140)."""
    from PyQt6.QtCore import Qt, QPointF, QRectF
    from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

    gambar = QPixmap(256, 256)
    gambar.fill(Qt.GlobalColor.transparent)
    p = QPainter(gambar)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(256 / 140, 256 / 140)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1a1f32"))
    p.drawRoundedRect(QRectF(0, 0, 140, 140), 32, 32)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#f8fafc"), 14))
    p.drawEllipse(QPointF(70, 70), 38, 38)
    p.setPen(QPen(QColor("#1a1f32"), 5))
    p.setBrush(QColor("#93d5ff"))
    p.drawEllipse(QPointF(100, 40), 13, 13)
    p.end()
    return QIcon(gambar)


def pasang_tray(app, win, fokus, keluar):
    """Mengembalikan fungsi untuk menutup jendela (sembunyi kalau tray tersedia)."""
    from PyQt6.QtNetwork import QLocalServer
    from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

    def tampilkan():
        win.showNormal() if win.isMinimized() else win.show()
        win.raise_()
        win.activateWindow()
        fokus()

    def bolak_balik():
        if win.isVisible() and not win.isMinimized():
            win.hide()
        else:
            tampilkan()

    app.setWindowIcon(_ikon())
    QLocalServer.removeServer(SOKET)  # sisa dari sesi yang berhenti mendadak
    server = QLocalServer(win)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)

    def ada_panggilan():
        sambungan = server.nextPendingConnection()
        pesan = b""
        if sambungan:
            sambungan.waitForReadyRead(200)
            pesan = bytes(sambungan.readAll())
            sambungan.close()
            sambungan.deleteLater()
        win.hide() if pesan == b"sembunyi" else bolak_balik()

    server.newConnection.connect(ada_panggilan)
    if not server.listen(SOKET):
        print(f"[Tray] Shortcut tidak aktif: {server.errorString()}")
    win.server_tunggal = server

    if not QSystemTrayIcon.isSystemTrayAvailable():
        return keluar

    app.setQuitOnLastWindowClosed(False)
    tray = QSystemTrayIcon(_ikon(), win)
    tray.setToolTip("Oryn")
    menu = QMenu(win)
    menu.addAction("Tampilkan / Sembunyikan").triggered.connect(bolak_balik)
    menu.addAction("Keluar").triggered.connect(keluar)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda alasan: bolak_balik() if alasan == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray.show()
    win.tray = tray
    return win.hide
