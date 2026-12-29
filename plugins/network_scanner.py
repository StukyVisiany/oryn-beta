import re
import shutil
import subprocess

def _deteksi_subnet_wifi() -> tuple[str, str]:
    """Mendeteksi interface jaringan aktif dan subnet CIDR-nya (misal: wlan0, 192.168.1.0/24)."""
    res = subprocess.run(["ip", "-br", "-4", "addr"], capture_output=True, text=True)
    for baris in res.stdout.splitlines():
        bagian = baris.split()
        if len(bagian) >= 3 and bagian[1] == "UP" and bagian[0] != "lo":
            iface = bagian[0]
            ip_cidr = bagian[2]  # contoh: 192.168.1.15/24
            ip_saja, prefix = ip_cidr.split("/")
            oktet = ip_saja.split(".")
            subnet = f"{oktet[0]}.{oktet[1]}.{oktet[2]}.0/{prefix}"
            return iface, subnet
    return "", ""

def cek_perangkat_wifi() -> str:
    """Memindai dan menampilkan daftar alamat IP perangkat lain yang terhubung ke jaringan Wi-Fi / LAN yang sama."""
    iface, subnet = _deteksi_subnet_wifi()
    if not subnet:
        return "Tidak ada koneksi Wi-Fi atau jaringan lokal yang aktif."

    # Gunakan nmap ping scan jika terpasang (paling lengkap & cepat)
    if shutil.which("nmap"):
        try:
            res = subprocess.run(["nmap", "-sn", subnet], capture_output=True, text=True, timeout=20)
            daftar_ip = re.findall(r"Nmap scan report for (.+)", res.stdout)
            if daftar_ip:
                hasil = "\n".join(f"- {item}" for item in daftar_ip)
                return f"Perangkat aktif di {iface} ({subnet}):\n{hasil}"
        except Exception as e:
            return f"Gagal memindai dengan nmap: {e}"

    # Fallback ke tabel ARP bawaan kernel (ip neigh)
    res = subprocess.run(["ip", "neigh", "show", "dev", iface], capture_output=True, text=True)
    aktif = [b for b in res.stdout.splitlines() if "FAILED" not in b and b.strip()]
    if aktif:
        return f"Perangkat tercatat di {iface} ({subnet}):\n" + "\n".join(f"- {b}" for b in aktif)

    return f"Terhubung ke {iface} ({subnet}), tapi belum ada perangkat lain terdeteksi. Pasang 'nmap' untuk pemindaian penuh."

TOOLS = [cek_perangkat_wifi]
