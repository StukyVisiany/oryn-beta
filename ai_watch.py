#!/usr/bin/env python3
import os
import re
import sys
import shlex
import shutil
import tempfile
import subprocess
from pathlib import Path

# Import berat (Gemini, PyQt6) sengaja ditunda sampai benar-benar ada error,
# supaya perintah biasa tidak jadi lambat di A4-5100.

def perlu_dipantau(perintah: list) -> bool:
    """Hanya perintah compile/install. Pencarian seperti 'pacman -Ss' dilewati."""
    if perintah and perintah[0] == "sudo":
        perintah = perintah[1:]
    if not perintah:
        return False
    nama, args = os.path.basename(perintah[0]), perintah[1:]

    if nama in ("pacman", "yay", "paru"):
        if not args:
            return nama != "pacman"  # 'yay' saja berarti update sistem
        op = args[0]
        if op.startswith("-S"):
            return not set(op[2:]) & set("silgp")
        return op.startswith(("-U", "-R")) or (nama != "pacman" and not op.startswith("-"))
    if nama in ("pip", "npm"):
        return bool(args) and args[0] in ("install", "ci", "run", "wheel")
    if nama == "cargo":
        return bool(args) and args[0] in ("build", "check", "install", "test")
    return True

def analisis_error(perintah, log_output):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "GEMINI_API_KEY belum diatur."

    baris_terakhir = "\n".join(log_output.splitlines()[-60:])

    prompt = f"""
    Kamu adalah asisten troubleshooting Arch Linux & compiler.
    User baru saja menjalankan perintah: `{perintah}`
    Proses tersebut GAGAL dengan log error terakhir berikut:

    --- LOG ERROR ---
    {baris_terakhir}
    --- END LOG ---

    Tugasmu:
    1. Jelaskan secara sangat singkat dan jelas (maksimal 2 kalimat) apa penyebab utama error/bug ini.
    2. Jika ada library, header, compiler, atau dependensi yang kurang di Arch Linux / AUR, sebutkan nama paket pastinya.
    3. Berikan 1 baris perintah terminal yang langsung bisa di-copy-paste user untuk memperbaikinya (misal: `sudo pacman -S ...` atau `yay -S ...`).
    Gunakan bahasa Indonesia yang santai, langsung ke inti, tanpa basa-basi.
    """

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return response.text or "Gemini tidak memberi jawaban."
    except Exception as e:
        return f"Gagal menghubungi Gemini API:\n{e}"

def jalankan_dan_rekam(perintah: list):
    """Jalankan lewat 'script' agar prompt [Y/n], warna, dan progress bar tetap normal."""
    fd, path_log = tempfile.mkstemp(prefix="oryn_watch_")
    os.close(fd)
    try:
        kode = subprocess.call(
            ["script", "-qefc", shlex.join(perintah), path_log],
            env={**os.environ, "SHELL": "/bin/sh"},
        )
        mentah = Path(path_log).read_bytes()[-20000:].decode("utf-8", errors="replace")
    finally:
        os.remove(path_log)
    bersih = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", mentah).replace("\r", "\n")
    bersih = re.sub(r"^Script (started|done).*$", "", bersih, flags=re.M)
    return kode, bersih.strip()

def tampilkan_popup_terpisah(judul, isi):
    """Popup di proses sendiri supaya terminal langsung bisa dipakai lagi."""
    kode = ("import sys; from overlay_ui import tampilkan_popup; "
            "tampilkan_popup(sys.argv[1], sys.argv[2], mode_error=True)")
    subprocess.Popen(
        [sys.executable, "-c", kode, judul, isi],
        cwd=Path(__file__).resolve().parent,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

def main():
    if len(sys.argv) < 2:
        print("Cara pakai: oryn-watch <perintah_compile_atau_install>")
        sys.exit(1)

    perintah = sys.argv[1:]

    # Tidak perlu dipantau, atau output sedang di-pipe: jalankan apa adanya
    if (not perlu_dipantau(perintah) or not shutil.which("script")
            or not (sys.stdin.isatty() and sys.stdout.isatty())):
        os.execvp(perintah[0], perintah)

    kode, log = jalankan_dan_rekam(perintah)

    # 130/143 = dibatalkan user; jawaban "n" di prompt pacman juga bukan error
    dibatalkan = kode in (130, 143) or re.search(r"\[[Yy]/[Nn]\]\s*[Nn]\s*$", log)
    if kode != 0 and not dibatalkan:
        perintah_str = shlex.join(perintah)
        print("\n[Oryn] Terdeteksi error, menganalisis...")
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", "-u", "critical", "-i", "dialog-error",
                            "Compile / Install Gagal!", perintah_str])
        hasil = analisis_error(perintah_str, log)
        print(hasil)
        tampilkan_popup_terpisah("AI Diagnosis - Error & Dependensi", hasil)

    sys.exit(kode)  # status asli diteruskan, jadi '; and' tetap benar

if __name__ == "__main__":
    main()
