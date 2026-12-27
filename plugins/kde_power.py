import shutil
import subprocess

def atur_kecerahan_layar(aksi: str, nilai_persen: int = 50, target_monitor: str = "semua") -> str:
    """Mengatur kecerahan monitor HDMI-A-1 dan VGA-1 di KDE Plasma Wayland.
    Parameter:
    - aksi: 'set' (atur ke nilai_persen 10-100), 'up' (85%), atau 'down' (40%)
    - nilai_persen: angka 10-100
    - target_monitor: 'semua', 'hdmi', atau 'vga'
    """
    aksi = aksi.lower().strip()
    target = target_monitor.lower().strip()

    if aksi == "down":
        persen = 40
    elif aksi == "up":
        persen = 85
    else:
        persen = max(10, min(100, int(nilai_persen)))

    hasil = []

    # 1. Atur VGA-1 melalui kscreen-doctor (supported di KWin)
    if target in ["semua", "vga", "2", ""] and shutil.which("kscreen-doctor"):
        r_vga = subprocess.run(
            ["kscreen-doctor", f"output.VGA-1.brightness.{persen}"],
            capture_output=True, text=True
        )
        if r_vga.returncode == 0:
            hasil.append(f"VGA-1 ({persen}%)")

    # 2. Atur HDMI-A-1 melalui ddcutil (DDC/CI)
    if target in ["semua", "hdmi", "1", ""] and shutil.which("ddcutil"):
        r_hdmi = subprocess.run(
            ["ddcutil", "setvcp", "10", str(persen)],
            capture_output=True, text=True
        )
        if r_hdmi.returncode == 0:
            hasil.append(f"HDMI-A-1 ({persen}%)")

    if hasil:
        return f"Kecerahan layar berhasil diubah untuk: {' dan '.join(hasil)}."

    return "Gagal mengubah kecerahan. Pastikan akses I2C atau kscreen-doctor tersedia."

def kontrol_power_sistem(aksi: str, tunda_menit: int = 0) -> str:
    """Mengatur daya dan layar KDE: 'lock', 'screen_off', 'sleep', 'shutdown', 'reboot', atau 'batal'."""
    aksi = aksi.lower().strip()
    try:
        if aksi == "lock":
            subprocess.Popen(["loginctl", "lock-session"])
            return "Layar berhasil dikunci."
        elif aksi == "screen_off":
            if shutil.which("kscreen-doctor"):
                subprocess.Popen(["kscreen-doctor", "--dpms", "off"])
                return "Semua monitor dimatikan (gerakkan mouse untuk menyalakan lagi)."
            return "Perintah kscreen-doctor tidak ditemukan."
        elif aksi == "batal":
            subprocess.run(["shutdown", "-c"], stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "sleep .* systemctl"], stderr=subprocess.DEVNULL)
            return "Jadwal shutdown atau sleep berhasil dibatalkan."
        elif aksi == "sleep":
            if tunda_menit > 0:
                detik = int(tunda_menit) * 60
                subprocess.Popen(
                    ["bash", "-c", f"sleep {detik} && systemctl suspend"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
                )
                return f"Komputer akan masuk mode sleep dalam {tunda_menit} menit."
            subprocess.Popen(["systemctl", "suspend"])
            return "Masuk ke mode sleep sekarang."
        elif aksi == "shutdown":
            if tunda_menit > 0:
                subprocess.run(["shutdown", "-h", f"+{int(tunda_menit)}"], check=True)
                return f"Komputer dijadwalkan mati dalam {tunda_menit} menit."
            subprocess.Popen(["systemctl", "poweroff"])
            return "Mematikan komputer sekarang."
        elif aksi == "reboot":
            if tunda_menit > 0:
                subprocess.run(["shutdown", "-r", f"+{int(tunda_menit)}"], check=True)
                return f"Komputer dijadwalkan restart dalam {tunda_menit} menit."
            subprocess.Popen(["systemctl", "reboot"])
            return "Merestart komputer sekarang."
        return "Aksi power tidak dikenali (gunakan: lock, screen_off, sleep, shutdown, reboot, atau batal)."
    except Exception as e:
        return f"Gagal menjalankan aksi power: {e}"

TOOLS = [atur_kecerahan_layar, kontrol_power_sistem]

