import os
import tempfile
import subprocess
from core import llm

def lihat_layar(pertanyaan: str = "Jelaskan apa yang sedang tampil di layar ini.") -> str:
    """Mengambil tangkapan layar saat ini dan menganalisis isi layar, teks, atau error yang terlihat."""
    fd, path_img = tempfile.mkstemp(suffix=".png", prefix="oryn_screen_")
    os.close(fd)

    try:
        # Tangkap layar aktif secara senyap menggunakan KDE Spectacle
        subprocess.run(["spectacle", "-b", "-n", "-o", path_img], check=True)
        with open(path_img, "rb") as f:
            img_bytes = f.read()

        jawaban = llm.tanya(f"{pertanyaan} (Jawab ringkas dalam Bahasa Indonesia tanpa emoji)", img_bytes)
        return jawaban or "Layar berhasil dipindai, namun tidak ada deskripsi."
    except Exception as e:
        return f"Gagal membaca layar: {e}"
    finally:
        if os.path.exists(path_img):
            os.remove(path_img)

TOOLS = [lihat_layar]
