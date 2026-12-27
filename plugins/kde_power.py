import shutil
import subprocess

def atur_kecerahan_layar(aksi: str, nilai_persen: int = 50) -> str:
    """Mengatur kecerahan layar laptop/monitor. Parameter aksi: 'set' (atur ke nilai_persen 1-100), 'up' (+10%), 'down' (-10%), atau 'cek'."""
    if not shutil.which("brightnessctl"):
        return "Perintah brightnessctl belum terpasang. Pasang dengan: sudo pacman -S brightnessctl"
    try:
        aksi = aksi.lower().strip()
        if aksi == "cek":
            cur = int(subprocess.check_output(["brightnessctl", "get"]).strip())
            maks = int(subprocess.check_output(["brightnessctl", "max"]).strip())
            return f"Kecerahan layar saat ini: {round((cur / maks) * 100)}%."
        elif aksi == "set":
            persen = max(1, min(100, int(nilai_persen)))
            subprocess.run(["brightnessctl", "set", f"{persen}%"], check=True, stdout=subprocess.DEVNULL)
            return f"Kecerahan layar diatur ke {persen}%."
        elif aksi == "up":
            subprocess.run(["brightnessctl", "set", "+10%"], check=True, stdout=subprocess.DEVNULL)
            return "Kecerahan layar dinaikkan 10%."
        elif aksi == "down":
            subprocess.run(["brightnessctl", "set", "10%-"], check=True, stdout=subprocess.DEVNULL)
            return "Kecerahan layar diturunkan 10%."
        return "Aksi tidak dikenali (gunakan: set, up, down, atau cek)."
    except Exception as e:
        return f"Gagal mengatur kecerahan layar: {e}"

def kontrol_power_sistem(aksi: str, tunda_menit: int = 0) -> str:
    """Mengatur daya dan layar KDE: 'lock' (kunci layar), 'screen_off' (matikan layar), 'sleep' (suspend), 'shutdown', 'reboot', atau 'batal' (batalkan jadwal mati)."""
    aksi = aksi.lower().strip()
    try:
        if aksi == "lock":
            subprocess.Popen(["loginctl", "lock-session"])
            return "Layar berhasil dikunci."

        elif aksi == "screen_off":
            if shutil.which("kscreen-doctor"):
                subprocess.Popen(["kscreen-doctor", "--dpms", "off"])
                return "Layar dimatikan (gerakkan mouse atau tekan tombol untuk menyalakan lagi)."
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
                return f"Komputer dijadwalkan mati (shutdown) dalam {tunda_menit} menit."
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
