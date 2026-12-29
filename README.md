# Oryn Beta

**Asisten desktop berbahasa Indonesia untuk Arch Linux (KDE Plasma 6, Wayland).** Perintah lewat teks atau suara, menjalankan aksi nyata di komputer, dan tetap ringan untuk prosesor hemat daya tanpa GPU karena AI-nya bisa memakai cloud.

> Masih beta. Sebagian fitur belum teruji penuh.

## Fitur

**Asisten**
- Terminal atau jendela overlay (`oryn --gui`), dengan suara masuk dan keluar.
- Membuka dan menutup aplikasi, mengelola file, timer, alarm, kalkulator, status sistem.
- Sampai 7 slot API key: berpindah otomatis kalau kuota habis, key ditolak, atau server gagal.
- `oryn-watch`: mendiagnosis perintah compile/instalasi yang gagal.

**Plugin**

| Kelompok | Kemampuan |
|---|---|
| Layar | Menjelaskan isi layar atau area pilihan, menunjuk tombol yang harus diklik |
| Media | Volume, kontrol pemutar, putar lagu di Spotify, jendela lirik yang mengikuti lagu |
| Sistem | Kecerahan dan daya, clipboard, perintah terminal, pasang paket |
| Informasi | Cuaca, jadwal sholat, perangkat di jaringan lokal |
| Pesan | Membaca chat WhatsApp (butuh layanan lokal terpisah yang belum ada di repo ini) |

## Instalasi

Untuk Fish shell:

```fish
git clone https://github.com/StukyVisiany/oryn-beta.git ~/Projects/oryn-beta
cd ~/Projects/oryn-beta
bash install.sh
```

`install.sh` akan meminta kamu memilih penyedia AI: Gemini, Claude, OpenCode Zen, atau server lokal. DeepSeek, OpenAI, OpenRouter, dan layanan berformat OpenAI lainnya diatur lewat menu **select voice and API key → API key AI** di overlay. Begitu ada slot terisi, slot itu dipakai menggantikan pengaturan `llm.py`. Kamu bisa memilih key ditampilkan atau disembunyikan saat diketik. API key Fish Audio (suara karakter) juga ditanyakan dan boleh dilewati. Key AI disimpan di `~/.config/oryn/config.json` (hanya bisa dibaca pemiliknya).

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

Opsional: `nmap` untuk pemindaian jaringan yang lebih lengkap.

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
llm.py             penyedia AI
overlay_ui.py      antarmuka PyQt6
chat_gelembung.py  gelembung chat
voice_io.py        suara masuk dan keluar
lirik_ui.py        jendela lirik
hantu.py           ikon hantu piksel
reaksi.py          celetukan saat ada plugin baru
penunjuk.py        penanda di layar
izin.py            dialog konfirmasi
tray.py            ikon tray
oryn-watch.fish    integrasi Fish
install.sh         pemasang
plugins/           fitur tambahan
docs/              catatan proyek
```

## Menambah plugin

Buat file `.py` di `plugins/` yang mengekspor daftar `TOOLS`. Docstring dan tipe parameter dipakai AI untuk memahami fungsinya.

```python
def sapa(nama: str) -> str:
    """Menyapa seseorang."""
    return f"Halo, {nama}."

TOOLS = [sapa]
```
