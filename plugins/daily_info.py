import os
import requests

KOTA_DEFAULT = os.environ.get("ORYN_KOTA") or "Cipatat, Bandung Barat"
# Koordinat perkiraan, lebih pasti daripada pencarian lewat nama kecamatan
KOORDINAT = {"cipatat": (-6.83, 107.38)}

def _nama_utama(kota: str) -> str:
    return kota.split(",")[0].lower().strip()

def cek_cuaca(kota: str = KOTA_DEFAULT) -> str:
    """Mengecek prakiraan cuaca terkini untuk kota tertentu (default: lokasi user)."""
    try:
        titik = KOORDINAT.get(_nama_utama(kota))
        lokasi = f"{titik[0]},{titik[1]}" if titik else requests.utils.quote(kota)
        url = f"https://wttr.in/{lokasi}?format=%C,+Suhu+%t,+Kelembapan+%h,+Angin+%w"
        resp = requests.get(url, timeout=8)
        if resp.status_code == 200:
            return f"{kota}: {resp.text.strip()}"
        return f"Gagal mengambil data cuaca untuk {kota}."
    except Exception as e:
        return f"Error cuaca: {e}"

def cek_jadwal_sholat(kota: str = KOTA_DEFAULT) -> str:
    """Mengecek jadwal waktu sholat hari ini untuk lokasi user (default) atau kota lain di Indonesia."""
    try:
        titik = KOORDINAT.get(_nama_utama(kota))
        if titik:
            url = "https://api.aladhan.com/v1/timings"
            params = {"latitude": titik[0], "longitude": titik[1], "method": 20}
        else:
            url = "https://api.aladhan.com/v1/timingsByCity"
            params = {"city": kota, "country": "Indonesia", "method": 20}
        resp = requests.get(url, params=params, timeout=8).json()
        t = resp["data"]["timings"]
        tgl = resp["data"]["date"]["readable"]
        return (
            f"Jadwal Sholat {kota} ({tgl}): "
            f"Subuh {t['Fajr']}, Dzuhur {t['Dhuhr']}, Ashar {t['Asr']}, "
            f"Maghrib {t['Maghrib']}, Isya {t['Isha']}."
        )
    except Exception as e:
        return f"Gagal mengambil jadwal sholat: {e}"

TOOLS = [cek_cuaca, cek_jadwal_sholat]
