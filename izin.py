"""Konfirmasi ke user sebelum AI menjalankan perintah atau menulis file."""
import html
import shutil
import subprocess

BATAS_TAMPIL = 1500


def minta_izin(judul: str, isi: str) -> bool:
    """True hanya kalau user menekan Yes. Tanpa kdialog, selalu ditolak."""
    # isi yang tidak bisa ditampilkan utuh tidak boleh disetujui
    if len(isi) > BATAS_TAMPIL or not shutil.which("kdialog"):
        return False
    # escape agar teks dari AI tidak bisa menyamarkan diri sebagai format
    aman = html.escape(isi).replace("\\", "&#92;")
    pesan = f"<qt><b>{html.escape(judul)}</b><pre style='white-space:pre-wrap'>{aman}</pre></qt>"
    try:
        hasil = subprocess.run(
            ["kdialog", "--title", "Oryn minta izin", "--warningyesno", pesan],
            timeout=120, stderr=subprocess.DEVNULL,
        )
        return hasil.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
