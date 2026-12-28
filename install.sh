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

for f in ai_assistant.py ai_watch.py requirements.txt oryn-watch.fish; do
    [[ -f "$DIR/$f" ]] || { echo "File tidak ada: $DIR/$f" >&2; exit 1; }
done

echo "==> Paket sistem"
sudo pacman -S --needed python fish kdialog libnotify mpv alsa-utils flac \
    wl-clipboard playerctl wireplumber spectacle libkscreen util-linux

echo "==> Virtual environment dan paket Python"
[[ -x "$DIR/.venv/bin/python" ]] || python -m venv "$DIR/.venv"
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

echo
echo "Selesai. Kalau API key belum diatur, jalankan di Fish:"
echo '    set -Ux GEMINI_API_KEY "API_KEY_KAMU"'
echo '    set -Ux FISH_API_KEY "API_KEY_FISH_AUDIO"   # opsional, untuk suara'
echo "Lalu buka terminal baru."
