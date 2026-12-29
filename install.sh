#!/usr/bin/env bash
# Pemasang Oryn Beta untuk Arch Linux + KDE Plasma. Jalankan: bash install.sh
set -euo pipefail

if [[ $EUID -eq 0 ]]; then
    echo "Jangan jalankan dengan sudo. Skrip akan meminta password saat perlu." >&2
    exit 1
fi

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HOME/.local/bin"
FISH_CONF="${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d"

for f in ai_assistant.py ai_watch.py core/llm.py requirements.txt oryn-watch.fish; do
    [[ -f "$DIR/$f" ]] || { echo "File tidak ada: $DIR/$f" >&2; exit 1; }
done

echo "==> Paket sistem"
sudo pacman -S --needed python fish kdialog libnotify mpv alsa-utils flac \
    wl-clipboard playerctl wireplumber spectacle libkscreen util-linux \
    xorg-xprop xcb-util-cursor

echo "==> Virtual environment dan paket Python"
# .venv yang dipindah atau diganti nama foldernya akan rusak, jadi dibuat ulang
if ! "$DIR/.venv/bin/pip" --version >/dev/null 2>&1; then
    python -m venv --clear "$DIR/.venv"
fi
"$DIR/.venv/bin/pip" install -r "$DIR/requirements.txt"

echo "==> Perintah oryn dan oryn-watch"
mkdir -p "$BIN"
pasang_launcher() {
    local nama="$1" skrip="$2" tujuan="$BIN/$1"
    # simpan launcher lama sebelum ditimpa
    if [[ -e "$tujuan" || -L "$tujuan" ]]; then
        mv "$tujuan" "$tujuan.bak"
    fi
    printf '#!/bin/sh\nexec %q %q "$@"\n' "$DIR/.venv/bin/python" "$DIR/$skrip" > "$tujuan"
    chmod +x "$tujuan"
    echo "    $tujuan"
}
pasang_launcher oryn ai_assistant.py
pasang_launcher oryn-watch ai_watch.py

echo "==> Integrasi Fish"
mkdir -p "$FISH_CONF"
cp "$DIR/oryn-watch.fish" "$FISH_CONF/oryn-watch.fish"
fish -c 'fish_add_path "$HOME/.local/bin"'

echo "==> API key"
read -rp "Tampilkan key saat diketik? [y/N] " tampil
export ORYN_TAMPIL_KEY="${tampil:-n}"
jawab=y
if [[ -f "$HOME/.config/oryn/config.json" ]]; then
    read -rp "Konfigurasi AI sudah ada. Ganti? [y/N] " jawab
fi
if [[ $jawab == [yY] ]]; then
    (cd "$DIR" && .venv/bin/python -m core.llm --setup)
fi

echo "==> Fish Audio untuk suara karakter (opsional, Enter untuk lewati)"
opsi=(-r)
[[ $ORYN_TAMPIL_KEY == [yY] ]] || opsi+=(-s)
read "${opsi[@]}" -p "API key Fish Audio: " fish_key
[[ $ORYN_TAMPIL_KEY == [yY] ]] || echo
if [[ -n $fish_key ]]; then
    ORYN_BARU="$fish_key" fish -c 'set -Ux FISH_API_KEY "$ORYN_BARU"'
fi

echo "==> Lokasi untuk cuaca dan jadwal sholat (ORYN_KOTA)"
lama="$(fish -c 'echo $ORYN_KOTA')"
bawaan="${lama:-Cipatat, Bandung Barat}"
read -rp "Nama tempat [$bawaan]: " kota
# nilai dikirim lewat environment agar tanda kutip di nama tempat tetap aman
ORYN_BARU="${kota:-$bawaan}" fish -c 'set -Ux ORYN_KOTA "$ORYN_BARU"'

echo
echo "Selesai."
echo "Lalu buka terminal baru."
