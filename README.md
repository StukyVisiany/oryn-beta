# Oryn Beta

Asisten desktop ringan berbasis Python untuk Arch Linux (KDE Plasma 6, Wayland). Semua pemrosesan AI dilakukan di cloud, jadi tetap ringan di prosesor hemat daya.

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

`install.sh` akan meminta kamu memilih penyedia AI: Gemini, Claude, OpenCode Zen, atau server lokal. Kamu bisa memilih key ditampilkan atau disembunyikan saat diketik. API key Fish Audio (suara karakter) juga ditanyakan dan boleh dilewati. Key AI disimpan di `~/.config/oryn/config.json` (hanya bisa dibaca pemiliknya).

Ganti penyedia kapan saja:

```fish
cd ~/Projects/oryn-beta
.venv/bin/python llm.py --setup
```

Fitur lihat layar butuh model yang mendukung gambar, dan perintah `oryn` butuh model yang mendukung tool calling.

Lokasi cuaca dan jadwal sholat juga ditanyakan saat instalasi. Untuk menggantinya:

```fish
set -Ux ORYN_KOTA "Nama Tempat"
```

Opsional, untuk suara karakter:

```fish
set -Ux FISH_API_KEY "API_KEY_FISH_AUDIO"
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

**Privasi:** saat perintah gagal, 60 baris terakhir outputnya dikirim ke penyedia AI yang kamu pilih. Fitur lihat layar dan clipboard juga mengirim isinya ke penyedia AI saat dipakai.

Periksa dulu nama paket yang disarankan (terutama dari AUR) sebelum memasang.

## Struktur

```text
ai_assistant.py    otak utama dan pemuat plugin
ai_watch.py        pemantau error
llm.py             penyedia AI dan API key
overlay_ui.py      antarmuka PyQt6
voice_io.py        suara masuk dan keluar
oryn-watch.fish    integrasi Fish
install.sh         pemasang
plugins/           fitur tambahan
```

## Menambah plugin

Buat file `.py` di `plugins/` yang mengekspor daftar `TOOLS`. Docstring dan tipe parameter dipakai AI untuk memahami fungsinya.

```python
def sapa(nama: str) -> str:
    """Menyapa seseorang."""
    return f"Halo, {nama}."

TOOLS = [sapa]
```
