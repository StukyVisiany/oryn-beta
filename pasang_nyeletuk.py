"""Sambungkan reaksi.py ke Oryn. Jalankan dari folder proyek."""
import shutil
from pathlib import Path

UBAHAN = [
    ("overlay_ui.py", "reaksi.pasang(",
     "    win.show()\n    entry.setFocus()\n    app.exec()",
     '    import reaksi\n    reaksi.pasang(win, box, lambda t: bicara_tts(t) if state["tts_aktif"] else None)\n'),
    ("ai_assistant.py", "eksentrik",
     '        "Jawab singkat dan santai',
     '        "Kepribadianmu eksentrik, ekspresif, dan emosional: boleh heran, ngambek kecil, atau antusias, "\n'
     '        "tapi tetap kerjakan permintaannya dan jujur soal hasilnya. Serius kalau soal error, "\n'
     '        "penghapusan, atau user sedang susah. "\n'),
]

rencana = []
for nama, penanda, jangkar, sisipan in UBAHAN:
    file = Path(nama)
    isi = file.read_text(encoding="utf-8")
    if penanda in isi:
        print(f"{nama}: sudah terpasang, dilewati.")
        continue
    if isi.count(jangkar) != 1:
        raise SystemExit(f"{nama}: titik sisip tidak cocok. Tidak ada file yang diubah.")
    hasil = isi.replace(jangkar, sisipan + jangkar)
    compile(hasil, nama, "exec")
    rencana.append((file, hasil))

if not Path("reaksi.py").exists():
    raise SystemExit("reaksi.py belum ada di folder ini. Tidak ada file yang diubah.")
for file, hasil in rencana:
    shutil.copy2(file, f"{file}.bak-nyeletuk")
    file.write_text(hasil, encoding="utf-8")
    print(f"{file}: terpasang, cadangan di {file}.bak-nyeletuk")
