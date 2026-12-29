import os
import re
import json
import asyncio
import signal
import threading
import tempfile
import subprocess
import speech_recognition as sr
import edge_tts

DEFAULT_VERMEIL_ID = "088a0f8ace2a499c8c173e373267bf34"
FALLBACK_EDGE_VOICE = "id-ID-GadisNeural"
SUARA = {
    "karakter": "Karakter (Fish)",
    "gadis": "Gadis (wanita)",
    "ardi": "Ardi (pria)",
}
EDGE_VOICE = {"gadis": FALLBACK_EDGE_VOICE, "ardi": "id-ID-ArdiNeural"}
_proses_suara = None
_path_suara = None
_generasi = 0  # naik setiap kali suara dihentikan
_kunci = threading.RLock()

def suara_terpilih() -> str:
    """Pilihan suara dari menu overlay, dipakai juga oleh mode terminal."""
    try:
        with open(os.path.expanduser("~/.config/oryn-beta.json"), encoding="utf-8") as f:
            kode = json.load(f).get("suara")
    except (OSError, ValueError, AttributeError):
        kode = None
    return kode if kode in SUARA else "karakter"

FISH_CONFIG = os.path.expanduser("~/.config/oryn/fish.json")

def _baca_fish() -> dict:
    try:
        with open(FISH_CONFIG, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}

def kunci_fish():
    """Key dari menu didahulukan, lalu environment."""
    return _baca_fish().get("api_key") or os.environ.get("FISH_API_KEY")

def id_suara_fish() -> str:
    return (_baca_fish().get("voice_id") or os.environ.get("VERMEIL_VOICE_ID")
            or DEFAULT_VERMEIL_ID)

def simpan_fish(**nilai):
    data = {**_baca_fish(), **nilai}
    os.makedirs(os.path.dirname(FISH_CONFIG), exist_ok=True)
    fd = os.open(FISH_CONFIG, os.O_WRONLY | os.O_CREAT, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        os.fchmod(f.fileno(), 0o600)  # hanya pemilik yang bisa membaca key
        f.truncate()
        json.dump(data, f)

def _hapus(path: str):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass

def hentikan_suara():
    global _proses_suara, _path_suara, _generasi
    with _kunci:
        _generasi += 1
        if _proses_suara and _proses_suara.poll() is None:
            try:
                # Matikan satu grup proses: bash sekaligus mpv
                os.killpg(_proses_suara.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        _hapus(_path_suara)
        _proses_suara = None
        _path_suara = None

def _putar_mp3(path_mp3: str, generasi: int):
    global _proses_suara, _path_suara
    with _kunci:
        if generasi != _generasi:  # sudah dibatalkan saat masih mengunduh
            _hapus(path_mp3)
            return
        _path_suara = path_mp3
        _proses_suara = subprocess.Popen(
            ["bash", "-c", 'mpv --no-video --really-quiet "$1"; rm -f "$1"', "bash", path_mp3],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )

def bicara_tts(teks: str):
    """Membacakan teks di thread terpisah supaya UI tidak macet."""
    hentikan_suara()

    teks_bersih = re.sub(r"[*`#_~\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", teks).strip()
    if not teks_bersih:
        return

    threading.Thread(target=_buat_dan_putar, args=(teks_bersih, _generasi), daemon=True).start()

def _buat_dan_putar(teks_bersih: str, generasi: int):
    """Suara Vermeil (Fish Audio) dengan fallback otomatis ke edge-tts."""
    fish_key = kunci_fish()
    vermeil_id = id_suara_fish()

    # 1. Coba pakai suara Vermeil via Fish Audio API (ringan di cloud)
    pilihan = suara_terpilih()
    if pilihan == "karakter" and fish_key and vermeil_id:
        try:
            from fish_audio_sdk import Session, TTSRequest
            fd, path_mp3 = tempfile.mkstemp(suffix=".mp3", prefix="vermeil_tts_")
            os.close(fd)

            session = Session(fish_key)
            with open(path_mp3, "wb") as f:
                for chunk in session.tts(TTSRequest(
                    reference_id=vermeil_id,
                    text=teks_bersih
                )):
                    f.write(chunk)

            _putar_mp3(path_mp3, generasi)
            return
        except Exception as e:
            print(f"[Info] Fish Audio gagal ({e}), beralih ke edge-tts...")

    # 2. Fallback otomatis ke edge-tts jika API key kosong/kuota habis
    async def _simpan_edge(path_mp3: str):
        communicate = edge_tts.Communicate(teks_bersih, EDGE_VOICE.get(pilihan, FALLBACK_EDGE_VOICE), rate="+25%")
        await communicate.save(path_mp3)

    try:
        fd, path_mp3 = tempfile.mkstemp(suffix=".mp3", prefix="arch_ai_tts_")
        os.close(fd)
        asyncio.run(_simpan_edge(path_mp3))
        _putar_mp3(path_mp3, generasi)
    except Exception as e:
        print(f"[TTS Error]: {e}")

def dengarkan_mic(durasi_detik: int = 5) -> str:
    """Merekam suara dari mikrofon lewat arecord dan mengubahnya ke teks Bahasa Indonesia."""
    fd, path_wav = tempfile.mkstemp(suffix=".wav", prefix="arch_ai_stt_")
    os.close(fd)

    try:
        subprocess.run(
            ["arecord", "-d", str(durasi_detik), "-f", "S16_LE", "-r", "16000", "-c", "1", "-q", path_wav],
            check=True
        )
        recognizer = sr.Recognizer()
        with sr.AudioFile(path_wav) as source:
            audio_data = recognizer.record(source)
        return recognizer.recognize_google(audio_data, language="id-ID")
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        return f"[Error Mic: {e}]"
    finally:
        if os.path.exists(path_wav):
            os.remove(path_wav)
