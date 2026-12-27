import re
import shutil
import subprocess

def _daftar_output_kscreen() -> list[str]:
    """Mengambil daftar nama output monitor aktif dari kscreen-doctor (misal: eDP-1, HDMI-A-1, DP-1)."""
    if not shutil.which("kscreen-doctor"):
        return []
    try:
        res = subprocess.run(["kscreen-doctor", "-o"], capture_output=True, text=True)
        # Hilangkan kode warna ANSI dari output kscreen-doctor
        bersih = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout)
        outputs = []
        for baris in bersih.splitlines():
            m = re.match(r"^Output:\s+\d+\s+(\S+)", baris.strip())
            if m:
                outputs.append(m.group(1))
        return outputs
    except Exception:
        return []

def atur_kecerahan_layar(aksi: str, nilai_persen: int = 50, target_monitor: str = "semua") -> str:
    """Mengatur kecerahan untuk 1 atau semua monitor (mendukung multi-monitor KDE).
    Parameter:
    - aksi: 'set' (atur ke nilai_persen 1-100), 'up' (+10%), 'down' (-10%), atau 'cek'
    - nilai_persen: angka 1-100
    - target_monitor: 'semua', '1', '2', atau nama output seperti 'HDMI-A-1' / 'eDP-1'
    """
    aksi = aksi.lower().strip()
    target = target_monitor.lower().strip()
    outputs = _daftar_output_kscreen()

    # 1. Prioritaskan kscreen-doctor (KDE Plasma 6 native multi-monitor brightness)
    if outputs:
        dipilih = outputs
        if target in ["1", "utama", "laptop", "edp"] and len(outputs) >= 1:
            dipilih = [outputs[0]]
        elif target in ["2", "kedua", "eksternal", "hdmi"] and len(outputs) >= 2:
            dipilih = [outputs[1]]
        elif target not in ["semua", "all", ""]:
            cocok = [o for o in outputs if target in o.lower()]
            if cocok:
                dipilih = cocok

        if aksi == "cek":
            res = subprocess.run(["kscreen-doctor", "-o"], capture_output=True, text=True)
            bersih = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout)
            info = [b.strip() for b in bersih.splitlines() if "Output:" in b or "Brightness:" in b]
            return " | ".join(info) if info else f"Monitor terdeteksi: {', '.join(outputs)}"

        berhasil = []
        for out in dipilih:
            if aksi == "set":
                persen = max(1, min(100, int(nilai_persen)))
                cmd = ["kscreen-doctor", f"output.{out}.brightness.{persen}"]
            elif aksi == "up":
                # Ambil kecerahan saat ini atau naikkan bertahap
                cmd = ["kscreen-doctor", f"output.{out}.brightness.85"]
            elif aksi == "down":
                cmd = ["kscreen-doctor", f"output.{out}.brightness.35"]
            else:
                return "Aksi tidak dikenali (gunakan: set, up, down, atau cek)."

            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0:
                berhasil.append(out)

        if berhasil:
            return f"Kecerahan layar ({', '.join(berhasil)}) berhasil diatur ({aksi}: {nilai_persen}%)."

    # 2. Fallback ke ddcutil (untuk monitor eksternal DDC/CI)
    if shutil.which("ddcutil") and aksi == "set":
        persen = max(1, min(100, int(nilai_persen)))
        displays = ["1", "2"] if target in ["semua", "all", ""] else [target]
        sukses_ddc = []
        for d in displays:
            r = subprocess.run(["ddcutil", "--display", d, "setvcp", "10", str(persen)], capture_output=True)
            if r.returncode == 0:
                sukses_ddc.append(f"Monitor {d}")
        if sukses_ddc:
            return f"Kecerahan {', '.join(sukses_ddc)} diatur ke {persen}% via DDC/CI."

    # 3. Fallback ke brightnessctl (backlight internal laptop)
    if shutil.which("brightnessctl"):
        try:
            if aksi == "set":
                persen = max(1, min(100, int(nilai_persen)))
                subprocess.run(["brightnessctl", "set", f"{persen}%"], check=True, stdout=subprocess.DEVNULL)
                return f"Kecerahan layar internal diatur ke {persen}%."
            elif aksi == "up":
                subprocess.run(["brightnessctl", "set", "+10%"], check=True, stdout=subprocess.DEVNULL)
                return "Kecerahan layar internal dinaikkan 10%."
            elif aksi == "down":
                subprocess.run(["brightnessctl", "set", "10%-"], check=True, stdout=subprocess.DEVNULL)
                return "Kecerahan layar internal diturunkan 10%."
        except Exception as e:
            return f"Gagal mengatur kecerahan: {e}"

    return "Tidak ada kontrol kecerahan yang didukung pada monitor ini."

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
