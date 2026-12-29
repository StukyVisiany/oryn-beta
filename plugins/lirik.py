"""Tool untuk membuka jendela lirik. Isi lirik tidak dikirim ke AI."""
import subprocess
import sys
from pathlib import Path

LAYAR = Path(__file__).resolve().parent.parent / "ui" / "lirik_ui.py"


def tampilkan_lirik() -> str:
    """Membuka jendela lirik lagu yang sedang diputar di Spotify.
    Pakai saat user minta lirik. Jangan menuliskan liriknya di jawaban.
    """
    if not LAYAR.exists():
        return "lirik_ui.py tidak ada di folder proyek."
    subprocess.Popen([sys.executable, "-m", "ui.lirik_ui"], cwd=LAYAR.parent.parent, start_new_session=True)
    return "Jendela lirik dibuka."


TOOLS = [tampilkan_lirik]
