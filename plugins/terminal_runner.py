import re
import shutil
import subprocess

def install_paket(nama_paket: str) -> str:
    """Menginstal aplikasi atau paket di Arch Linux (mendukung repo resmi pacman dan AUR via yay/paru), dipantau dengan oryn-watch."""
    paket = re.sub(r"[^a-zA-Z0-9._+-]", "", nama_paket.strip())
    if not paket:
        return "Nama paket tidak valid."

    # Cek apakah paket ada di repositori resmi pacman
    cek_pacman = subprocess.run(["pacman", "-Si", paket], capture_output=True)
    if cek_pacman.returncode == 0:
        cmd_install = f"oryn-watch sudo pacman -S {paket}"
    elif shutil.which("yay"):
        cmd_install = f"oryn-watch yay -S {paket}"
    elif shutil.which("paru"):
        cmd_install = f"oryn-watch paru -S {paket}"
    else:
        cmd_install = f"oryn-watch sudo pacman -S {paket}"

    # Buka Konsole agar user bisa memasukkan password sudo & memantau progres
    if shutil.which("konsole"):
        subprocess.Popen(
            ["konsole", "--hold", "-e", "fish", "-c", cmd_install],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        return f"Membuka terminal Konsole untuk menjalankan: `{cmd_install}`"

    return f"Konsole tidak ditemukan. Jalankan manual di terminal: `{cmd_install}`"

def jalankan_perintah_terminal(perintah: str, buka_di_konsole: bool = False) -> str:
    """Menjalankan perintah terminal/CLI di Arch Linux (misal: 'adb connect 192.168.1.5', 'adb devices', 'fastboot devices', 'ip a').
    Set buka_di_konsole=True jika perintah butuh interaksi berkelanjutan atau password.
    """
    cmd = perintah.strip()
    if not cmd:
        return "Perintah kosong."

    # Filter keamanan dasar untuk mencegah perintah penghapusan destruktif
    pola_berbahaya = [r"rm\s+-rf\s+/", r"mkfs", r"dd\s+if=", r":\(\)\{\s*:\|:&\s*\};:"]
    if any(re.search(p, cmd) for p in pola_berbahaya):
        return "Demi keamanan, perintah destruktif diblokir."

    # Deteksi otomatis jika perintah membutuhkan sudo atau interaksi layar penuh
    if cmd.startswith("sudo ") or buka_di_konsole:
        if shutil.which("konsole"):
            subprocess.Popen(
                ["konsole", "--hold", "-e", "fish", "-c", cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True
            )
            return f"Menjalankan `{cmd}` di jendela Konsole."
        return f"Perintah butuh terminal interaktif: `{cmd}`"

    # Jalankan perintah singkat di latar belakang (seperti adb connect, adb devices, ping, dll.)
    try:
        res = subprocess.run(
            ["fish", "-c", cmd],
            capture_output=True,
            text=True,
            timeout=15
        )
        output = (res.stdout + "\n" + res.stderr).strip()
        if not output:
            return f"Perintah `{cmd}` selesai dijalankan (exit code {res.returncode})."
        return f"Output `{cmd}`:\n{output[:2500]}"
    except subprocess.TimeoutExpired:
        return f"Perintah `{cmd}` berjalan terlalu lama (timeout 15 detik). Coba jalankan di Konsole."
    except Exception as e:
        return f"Gagal menjalankan perintah: {e}"

TOOLS = [install_paket, jalankan_perintah_terminal]
