\# Project Context & Handoff: Oryn Beta (\`StukyVisiany/oryn-beta\`)


Dokumen ini berisi ringkuman lengkap arsitektur, spesifikasi lingkungan sistem, daftar fitur/plugin, serta catatan solusi teknis proyek \*\*Oryn Beta\*\* agar dapat langsung dilanjutkan di sesi AI berikutnya (Gemini, Claude, maupun OpenCode).


---


\#\# 1. Spesifikasi Sistem & Lingkungan Kerja

\* \*\*OS:\*\* Arch Linux

\* \*\*Desktop Environment & Compositor:\*\* KDE Plasma 6 (sesi \*\*Wayland\*\* / \`\\$XDG\_SESSION\_TYPE = wayland\`)

\* \*\*Shell:\*\* Fish shell (\`set -Ux\` untuk environment variables; jangan gunakan sintaks Bash seperti \`export\` atau heredoc \`cat \<\< 'EOF'\` dalam instruksi terminal)

\* \*\*Hardware:\*\*

  \* \*\*CPU:\*\* AMD A4-5100 (APU quad-core hemat daya tanpa GPU diskrit; hindari inferensi model lokal berat seperti RVC/LLM lokal, selalu prioritaskan pemrosesan cloud API)

  \* \*\*Dual Monitor:\*\* \`HDMI-A-1\` (utama, 1360x768) + \`VGA-1\` (sekunder, 1024x768)

\* \*\*Repositori GitHub:\*\* \`https://github.com\` (User: \`StukyVisiany\`)

\* \*\*Direktori Proyek Lokal:\*\* \`~/Projects/oryn-beta\`

\* \*\*Global CLI Launchers (\`~/.local/bin/\`):\*\*

  \* \`oryn\` -\> menjalankan \`ai\_assistant.py\` (mode terminal interaktif, argumen satu baris, atau \`oryn --gui\` untuk jendela chat overlay)

  \* \`oryn-watch\` -\> menjalankan \`ai\_watch.py\` (wrapper pemantau error compile/instalasi)


---


\#\# 2. Environment Variables (Fish Shell)

Variabel berikut sudah disimpan secara universal (\`set -Ux\`) di sistem:

\* \`GEMINI\_API\_KEY\`: API key Google Gemini (menggunakan model \*\*\`gemini-3.5-flash-lite\`\*\* via SDK \`google-genai\`)

\* \`FISH\_API\_KEY\`: API key Fish Audio (tipe Classic) untuk cloud Text-to-Speech

\* \`VERMEIL\_VOICE\_ID\`: Model ID suara karakter di Fish Audio (saat ini diatur ke \`99d04b0bd5d7420cba8ba4c61f7dfa76\`; sebelumnya sempat memakai \`088a0f8ace2a499c8c173e373267bf34\`)


---


\#\# 3. Struktur Direktori Proyek (\`~/Projects/oryn-beta/\`)

\`\`\`text

~/Projects/oryn-beta/

├── .venv/                  \# Python virtual environment terisolasi

├── .gitignore              \# Mengabaikan .venv/, \_\_pycache\_\_/, \*.pyc, .env

├── requirements.txt        \# google-genai, ddgs, requests, psutil, PyQt6, SpeechRecognition, edge-tts, fish-audio-sdk

├── README.md               \# Dokumentasi utama repositori

├── ai\_assistant.py         \# Otak utama asisten (Gemini Function Calling + auto-loader plugin)

├── ai\_watch.py             \# Pemantau error compile/install + popup diagnosis tengah layar

├── overlay\_ui.py           \# Antarmuka PyQt6 Liquid Glass (frameless, draggable, multi-turn chat)

├── voice\_io.py             \# Modul STT (arecord + Google Speech) & TTS (Fish Audio + fallback edge-tts)

└── plugins/                \# Direktori plugin modular (dimuat otomatis jika mengekspor list \`TOOLS\`)

    ├── vision.py           \# Screen Vision via KDE Spectacle + Gemini Vision

    ├── media\_control.py    \# Kontrol volume PipeWire (wpctl) & media (playerctl)

    ├── clipboard.py        \# Baca/salin clipboard Wayland (wl-paste / wl-copy) & xclip

    ├── daily\_info.py       \# Prakiraan cuaca (wttr.in) & jadwal sholat (Aladhan API)

    └── kde\_power.py        \# Kontrol kecerahan multi-monitor (kscreen-doctor) & daya sistem (lock/sleep/shutdown)

\`\`\`


---


\#\# 4. Arsitektur & Fitur Utama


\#\#\# A. Otak Utama (\`ai\_assistant.py\`)

\* Menggunakan \`client.chats.create(model="gemini-3.5-flash-lite")\` untuk sesi percakapan multi-turn dengan \*Automatic Function Calling\* (AFC) tanpa peringatan SDK, dilengkapi penanganan error \`503 UNAVAILABLE\`.

\* \*\*Aturan Kepribadian AI:\*\* Menjawab ringkas, santai dalam Bahasa Indonesia, dan \*\*dilarang keras menggunakan emoji atau emotikon\*\*.

\* \*\*Built-in Tools:\*\*

  \* \`cek\_status\_sistem()\`: Mengecek persentase CPU, pemakaian RAM, dan suhu sensor hardware via \`psutil\` / \`/sys/class/thermal\`.

  \* \`buka\_aplikasi(nama\_aplikasi)\`: Memindai file \`.desktop\` di \`~/.local/share/applications\`, \`/usr/share/applications\`, dan Flatpak; memfilter \`NoDisplay=true\`, memvalidasi path biner, serta menjalankan proses dengan \`env=os.environ.copy()\` dan \`cwd\` yang sesuai (penting untuk game launcher seperti Horizon).

  \* \`tutup\_aplikasi(nama\_aplikasi)\`: Mencocokkan nama proses dan biner \`.desktop\` untuk menutup aplikasi berjalan via \`psutil\` sambil melindungi proses inti KDE/Wayland (\`kwin\_wayland\`, \`plasmashell\`, dll.).

  \* \`buka\_folder()\`, \`cari\_browser()\`, \`cari\_gambar()\` (buka di browser atau unduh via \`ddgs\`), \`buat\_file\_atau\_folder()\`, \`edit\_file()\`, \`pasang\_timer()\`, \`atur\_alarm()\`, dan \`hitung\_matematika()\`.

\* \*\*Dynamic Plugin Loader (\`muat\_semua\_plugin()\`):\*\* Memindai seluruh file \`.py\` di folder \`plugins/\` menggunakan \`importlib.util\` dan menggabungkan \`modul.TOOLS\` ke daftar \*tools\* Gemini secara otomatis.


\#\#\# B. Pemantau Error Compile & Instalasi (\`ai\_watch.py\`)

\* Membungkus perintah terminal (\`oryn-watch \<perintah\>\`), menampilkan \`stdout\`/\`stderr\` secara \*real-time\*, dan menyimpan buffer log terakhir.

\* Saat terjadi kegagalan (\`returncode != 0\`), mengirim notifikasi kritis (\`notify-send\`), meminta diagnosis singkat + nama paket Arch Linux/AUR yang kurang ke Gemini, lalu menampilkannya di jendela \*overlay\* PyQt6 lengkap dengan tombol salin perintah perbaikan.


\#\#\# C. Antarmuka Liquid Glass (\`overlay\_ui.py\`)

\* Menggunakan \`PyQt6\` dengan gaya gelap transparan \*Liquid Glass\* (\`WA\_TranslucentBackground\`, gradasi refleksi kaca, dan drop shadow).

\* \*\*Draggable di Wayland:\*\* Menggunakan flag \`Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint\` dan memanggil \`self.windowHandle().startSystemMove()\` pada \`mousePressEvent\` agar KWin KDE Wayland mengizinkan jendela digeser bebas dengan mouse.

\* Menjalankan pemrosesan AI dan perekaman suara di \`QThread\` terpisah (\`WorkerAI\`, \`WorkerSTT\`) agar UI tidak macet saat menunggu API.


\#\#\# D. Modul Suara (\`voice\_io.py\`)

\* \*\*STT:\*\* Merekam audio mono 16kHz selama 5 detik via \`arecord\` (\`alsa-utils\`) dan transkripsi Bahasa Indonesia menggunakan \`SpeechRecognition\`.

\* \*\*TTS:\*\* Membersihkan simbol markdown serta karakter emoji, lalu memutar audio dari \*\*Fish Audio API\*\* via \`mpv\` di latar belakang. Jika \`FISH\_API\_KEY\` kosong atau gagal, otomatis fallback ke \*\*\`edge-tts\`\*\* (\`id-ID-GadisNeural\`, \`rate="+25%"\`).


---


\#\# 5. Catatan Teknis & Solusi Bug yang Sudah Diterapkan

1. \*\*Kontrol Kecerahan Multi-Monitor (\`HDMI-A-1\` + \`VGA-1\`) di Wayland:\*\* Di Plasma 6.8.4 kedua layar mendukung kecerahan lewat \`kscreen-doctor output.<nama>.brightness.<0-100>\`, dipakai di \`plugins/kde\_power.py\`. Jangan pakai \`gammastep -m wayland\`: gagal di KWin (\`Could not control gamma\`).

2. \*\*Konflik File \`.desktop\` Tersembunyi:\*\* Beberapa aplikasi memiliki entri \`.desktop\` ganda dengan \`NoDisplay=true\` dan biner tidak valid. Fungsi \`buka\_aplikasi\` wajib melewati \`NoDisplay=true\` dan memverifikasi keberadaan eksekutor utamanya.

3. \*\*Pelafalan TTS Lintas Bahasa:\*\* Model suara Fish Audio berbasis dataset bahasa Inggris terdengar beraksen asing saat membaca teks bahasa Indonesia; gunakan \`edge-tts\` untuk bahasa Indonesia yang natural atau atur balasan AI ke bahasa Inggris jika memakai model karakter Fish Audio.


---


\#\# 6. Panduan untuk Sesi AI Selanjutnya

\* Selalu berikan perintah terminal dalam sintaks \*\*Fish shell\*\* (hindari heredoc Bash \`cat \<\< 'EOF'\`).

\* Untuk menambahkan kemampuan baru, cukup buat file \`.py\` baru di dalam \`~/Projects/oryn-beta/plugins/\` berisi \`TOOLS = \[fungsi1, fungsi2\]\` tanpa perlu mengubah \`ai\_assistant.py\`.

\* Jaga seluruh dependensi tetap ringan dan hemat RAM/CPU mengingat keterbatasan prosesor \*\*AMD A4-5100\*\*.
