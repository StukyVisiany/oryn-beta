# Oryn Beta

Asisten desktop ringan berbasis Python dan Gemini API untuk Arch Linux (KDE Plasma 6, Wayland). Semua pemrosesan AI dilakukan di cloud, jadi tetap ringan di prosesor hemat daya.

## Fitur

- **oryn**: asisten bahasa alami di terminal atau jendela overlay (teks dan suara).
  - Membuka dan menutup aplikasi, membuka folder, mencari di browser, mengunduh gambar
  - Membuat dan mengedit file, kalkulator, timer, alarm, status sistem
- **oryn-watch**: memantau perintah compile/instalasi. Kalau gagal, muncul diagnosis dan saran perbaikan.
- **Plugin**: lihat layar, volume dan media, clipboard, cuaca, jadwal sholat, kecerahan dan daya.

## Instalasi

Untuk Fish shell:

```fish
git clone https://github.com/StukyVisiany/oryn-beta.git ~/Projects/oryn-beta
cd ~/Projects/oryn-beta
bash install.sh
```

Atur API key (sekali saja), lalu buka terminal baru:

```fish
set -Ux GEMINI_API_KEY "API_KEY_KAMU"
set -Ux FISH_API_KEY "API_KEY_FISH_AUDIO"  # opsional
```

Tanpa `FISH_API_KEY`, suara memakai `edge-tts`.

## Pemakaian

```fish
oryn                          # mode interaktif
oryn "cek cuaca hari ini"     # satu perintah
oryn --gui                    # jendela overlay
```

### oryn-watch

Di Fish, perintah berikut dipantau otomatis: `pacman`, `yay`, `paru`, `makepkg`, `make`, `cmake`, `ninja`, `cargo`, `pip`, `npm` (termasuk dengan `sudo`).

```fish
sudo pacman -S nama-paket     # otomatis dipantau
command make                  # lewati pemantauan sekali
rm ~/.config/fish/conf.d/oryn-watch.fish   # matikan (buka terminal baru)
```

**Privasi:** saat perintah gagal, 60 baris terakhir outputnya dikirim ke Gemini. Fitur lihat layar dan clipboard juga mengirim isinya ke Gemini saat dipakai.

Periksa dulu nama paket yang disarankan (terutama dari AUR) sebelum memasang.

## Struktur

```text
ai_assistant.py    otak utama dan pemuat plugin
ai_watch.py        pemantau error
overlay_ui.py      antarmuka PyQt6
voice_io.py        suara masuk dan keluar
oryn-watch.fish    integrasi Fish
install.sh         pemasang
plugins/           fitur tambahan
```

## Menambah plugin

Buat file `.py` di `plugins/` yang mengekspor daftar `TOOLS`. Docstring dan tipe parameter dipakai Gemini untuk memahami fungsinya.

```python
def sapa(nama: str) -> str:
    """Menyapa seseorang."""
    return f"Halo, {nama}."

TOOLS = [sapa]
```
