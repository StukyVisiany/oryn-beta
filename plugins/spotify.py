"""Putar musik di Spotify desktop lewat MPRIS, tanpa mengklik apa pun."""
import re
import subprocess
import time
from urllib.parse import quote

TRACK = re.compile(r"open\.spotify\.com/(?:intl-[\w-]+/)?track/(\w+)")


def _player(*argumen):
    return subprocess.run(["playerctl", "-p", "spotify", *argumen],
                          capture_output=True, text=True, timeout=5)


def _siapkan() -> bool:
    """Buka Spotify kalau belum jalan, tunggu sampai bisa dikendalikan."""
    if _player("status").returncode == 0:
        return True
    subprocess.Popen(["xdg-open", "spotify:"], stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(40):  # A4-5100 butuh waktu
        time.sleep(1)
        if _player("status").returncode == 0:
            time.sleep(3)
            return True
    return False


def _cari(lagu: str):
    """(uri, judul) lagu pertama yang ditemukan di web, atau None."""
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            for h in ddgs.text(f"{lagu} site:open.spotify.com/track", max_results=8):
                cocok = TRACK.search(h.get("href", ""))
                if cocok:
                    return f"spotify:track:{cocok.group(1)}", h.get("title", "")
    except Exception:
        pass
    return None


def putar_spotify(lagu: str = "") -> str:
    """Memutar musik di Spotify desktop. Isi lagu dengan judul dan penyanyi,
    atau kosongkan untuk melanjutkan lagu terakhir. Pakai setiap kali user minta memutar lagu di Spotify.
    """
    try:
        if not _siapkan():
            return "Spotify tidak bisa dikendalikan. Pastikan terpasang dan sudah login."
        if not lagu.strip():
            _player("play")
        else:
            hasil = _cari(lagu)
            if not hasil:
                subprocess.Popen(["xdg-open", f"spotify:search:{quote(lagu)}"])
                return "Lagunya tidak ketemu otomatis, jadi hanya halaman pencarian yang dibuka. Belum diputar."
            _player("open", hasil[0])
        time.sleep(2)
        status = _player("status").stdout.strip()
        kini = _player("metadata", "--format", "{{artist}} - {{title}}").stdout.strip()
        if status != "Playing":
            return f"Perintah terkirim, tapi Spotify belum memutar (status: {status or 'tidak diketahui'})."
        return f"Sedang memutar: {kini}"
    except Exception as e:
        return f"Gagal mengendalikan Spotify: {e}"


TOOLS = [putar_spotify]
