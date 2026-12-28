import re
import shutil
import subprocess

def _ambil_output_wayland() -> list[str]:
    """Mengambil daftar output aktif dari kscreen-doctor (misal: HDMI-A-1, VGA-1)."""
    if not shutil.which("kscreen-doctor"):
        return []
    res = subprocess.run(["kscreen-doctor", "-o"], capture_output=True, text=True)
    bersih = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout)
    outputs = []
    for baris in bersih.splitlines():
        m = re.match(r"^Output:\s+\d+\s+(\S+)", baris.strip())
        if m:
            outputs.append(m.group(1))
    return outputs

def atur_kecerahan_layar(aksi: str, nilai_persen: int = 50, target_monitor: str = "semua") -> str:
    """Mengatur kecerahan monitor HDMI dan VGA di KDE Plasma Wayland.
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

    outputs = _ambil_output_wayland()
    if not outputs:
        return "Perintah kscreen-doctor tidak menemukan monitor aktif."

    if "hdmi" in target:
        dipilih = [o for o in outputs if "hdmi" in o.lower()] or outputs
    elif "vga" in target:
        dipilih = [o for o in outputs if "vga" in o.lower()] or outputs
    else:
        dipilih = outputs

    berhasil = []
    for out in dipilih:
        r = subprocess.run(
            ["kscreen-doctor", f"output.{out}.brightness.{persen}"],
            capture_output=True, text=True
        )
        if r.returncode == 0:
            berhasil.append(out)

    # Sinkronkan juga backlight hardware HDMI lewat ddcutil jika tersedia
    if shutil.which("ddcutil") and ("hdmi" in target or target == "semua"):
        subprocess.run(
            ["ddcutil", "--display", "1", "setvcp", "10", str(persen)],
            capture_output=True
        )

    if berhasil:
        return f"Kecerahan layar ({', '.join(berhasil)}) berhasil diatur ke {persen}%."

    return f"Gagal mengatur kecerahan untuk {', '.join(dipilih)}."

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
