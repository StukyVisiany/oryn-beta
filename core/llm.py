"""Satu pintu ke semua penyedia AI: Gemini, Claude, OpenCode Zen, atau server lokal.

Atur ulang kapan saja:  .venv/bin/python -m core.llm --setup
"""
import os
import sys
import json
import base64
import inspect
import getpass
from pathlib import Path

import requests

CONFIG_PATH = Path.home() / ".config" / "oryn" / "config.json"
MAKS_PUTARAN = 8  # batas panggilan tool berantai per pesan

PENYEDIA = {
    "gemini": {"label": "Google Gemini", "model": "gemini-3.5-flash-lite", "env": "GEMINI_API_KEY"},
    "claude": {"label": "Anthropic Claude", "model": "claude-haiku-5-5", "env": "ANTHROPIC_API_KEY",
               "base_url": "https://api.anthropic.com/v1"},
    "opencode": {"label": "OpenCode Zen", "model": "big-pickle", "env": "OPENCODE_API_KEY",
                 "base_url": "https://opencode.ai/inference/openai/v1"},
    "lokal": {"label": "Lokal (Ollama / llama.cpp)", "model": "llama3.2:3b", "env": None,
              "base_url": "http://localhost:11434/v1"},
}

def muat_config() -> dict:
    data = {}
    if CONFIG_PATH.exists():
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    nama = data.get("penyedia", "gemini")
    if nama not in PENYEDIA:
        raise RuntimeError(f"Penyedia '{nama}' tidak dikenal. Jalankan: python -m core.llm --setup")
    info = PENYEDIA[nama]
    cfg = {**info, **{k: v for k, v in data.items() if v}, "penyedia": nama}
    if info["env"]:
        cfg["api_key"] = cfg.get("api_key") or os.environ.get(info["env"])
        if not cfg["api_key"]:
            raise RuntimeError(f"API key {info['label']} belum diatur. Jalankan: python -m core.llm --setup")
    return cfg

def _skema(fungsi) -> dict:
    tipe = {int: "integer", float: "number", bool: "boolean"}
    props, wajib = {}, []
    for nama, p in inspect.signature(fungsi).parameters.items():
        props[nama] = {"type": tipe.get(p.annotation, "string")}
        if p.default is inspect.Parameter.empty:
            wajib.append(nama)
    return {"type": "object", "properties": props, "required": wajib}

def _post(url, headers, body):
    r = requests.post(url, headers=headers, json=body, timeout=180)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()

class _Chat:
    def __init__(self, cfg, tools, sistem):
        self.cfg, self.sistem = cfg, sistem
        self.fungsi = {f.__name__: f for f in tools}
        self.riwayat = []

    def _jalankan(self, nama, argumen) -> str:
        try:
            return str(self.fungsi[nama](**argumen))
        except Exception as e:
            return f"Gagal menjalankan {nama}: {e}"

class _ChatGemini(_Chat):
    def __init__(self, cfg, tools, sistem):
        super().__init__(cfg, tools, sistem)
        from google import genai
        from google.genai import types
        self.client = genai.Client(api_key=cfg["api_key"])
        self.chat = self.client.chats.create(
            model=cfg["model"],
            config=types.GenerateContentConfig(
                system_instruction=sistem or None, tools=tools or None, temperature=0.2),
        )

    def send(self, pesan, gambar=None) -> str:
        if gambar:
            from google.genai import types
            pesan = [types.Part.from_bytes(data=gambar, mime_type="image/png"), pesan]
        return self.chat.send_message(pesan).text or ""

class _ChatClaude(_Chat):
    def send(self, pesan, gambar=None) -> str:
        if gambar:
            pesan = [{"type": "image", "source": {
                "type": "base64", "media_type": "image/png",
                "data": base64.b64encode(gambar).decode()}},
                {"type": "text", "text": pesan}]
        riwayat = self.riwayat + [{"role": "user", "content": pesan}]
        tools = [{"name": n, "description": inspect.getdoc(f) or n, "input_schema": _skema(f)}
                 for n, f in self.fungsi.items()]
        for _ in range(MAKS_PUTARAN):
            body = {"model": self.cfg["model"], "max_tokens": 4096, "messages": riwayat}
            if self.sistem:
                body["system"] = self.sistem
            if tools:
                body["tools"] = tools
            data = _post(f"{self.cfg['base_url']}/messages",
                         {"x-api-key": self.cfg["api_key"], "anthropic-version": "2023-06-01"}, body)
            riwayat.append({"role": "assistant", "content": data["content"]})
            panggilan = [b for b in data["content"] if b["type"] == "tool_use"]
            if not panggilan:
                self.riwayat = riwayat
                return "".join(b.get("text", "") for b in data["content"] if b["type"] == "text")
            riwayat.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": b["id"],
                 "content": self._jalankan(b["name"], b["input"])} for b in panggilan]})
        return "Berhenti: terlalu banyak langkah berantai."

class _ChatOpenAI(_Chat):
    """Format OpenAI chat/completions: dipakai OpenCode Zen dan server lokal."""
    def send(self, pesan, gambar=None) -> str:
        if gambar:
            uri = "data:image/png;base64," + base64.b64encode(gambar).decode()
            pesan = [{"type": "text", "text": pesan},
                     {"type": "image_url", "image_url": {"url": uri}}]
        riwayat = self.riwayat + [{"role": "user", "content": pesan}]
        tools = [{"type": "function", "function": {
            "name": n, "description": inspect.getdoc(f) or n, "parameters": _skema(f)}}
            for n, f in self.fungsi.items()]
        awal = [{"role": "system", "content": self.sistem}] if self.sistem else []
        headers = {}
        if self.cfg.get("api_key"):
            headers["Authorization"] = f"Bearer {self.cfg['api_key']}"
        for _ in range(MAKS_PUTARAN):
            body = {"model": self.cfg["model"], "messages": awal + riwayat}
            if tools:
                body["tools"] = tools
            balasan = _post(f"{self.cfg['base_url'].rstrip('/')}/chat/completions",
                            headers, body)["choices"][0]["message"]
            riwayat.append(balasan)
            if not balasan.get("tool_calls"):
                self.riwayat = riwayat
                return balasan.get("content") or ""
            for c in balasan["tool_calls"]:
                try:
                    argumen = json.loads(c["function"]["arguments"] or "{}")
                    hasil = self._jalankan(c["function"]["name"], argumen)
                except json.JSONDecodeError as e:
                    hasil = f"Argumen tool tidak valid: {e}"
                riwayat.append({"role": "tool", "tool_call_id": c["id"], "content": hasil})
        return "Berhenti: terlalu banyak langkah berantai."

def buat_chat(tools=(), sistem="", cfg=None):
    if cfg is None:
        from plugins import api_key
        if api_key.ada_isi():
            return api_key.ChatBergilir(list(tools), sistem)
    cfg = cfg or muat_config()
    kelas = {"gemini": _ChatGemini, "claude": _ChatClaude}.get(cfg["penyedia"], _ChatOpenAI)
    return kelas(cfg, list(tools), sistem)

def tanya(prompt: str, gambar: bytes = None) -> str:
    """Sekali tanya tanpa tools (untuk oryn-watch dan lihat layar)."""
    return buat_chat().send(prompt, gambar)

def setup():
    print("Pilih penyedia AI:")
    daftar = list(PENYEDIA)
    for i, nama in enumerate(daftar, 1):
        print(f"  {i}. {PENYEDIA[nama]['label']}")
    while True:
        pilih = input("Nomor: ").strip()
        if pilih.isdigit() and 1 <= int(pilih) <= len(daftar):
            break
    nama = daftar[int(pilih) - 1]
    info = PENYEDIA[nama]
    data = {"penyedia": nama}

    if info["env"]:
        ada = os.environ.get(info["env"])
        petunjuk = f" (Enter = pakai {info['env']})" if ada else ""
        tampil = os.environ.get("ORYN_TAMPIL_KEY") or input("Tampilkan key saat diketik? [y/N] ")
        baca = input if tampil.strip().lower() == "y" else getpass.getpass
        while True:
            key = baca(f"API key {info['label']}{petunjuk}: ").strip()
            if key or ada:
                break
            print("API key wajib diisi.")
        data["api_key"] = key
    else:
        print("Catatan: model lokal terlalu berat untuk A4-5100. Sebaiknya server ada di PC lain.")
        data["base_url"] = input(f"Alamat server [{info['base_url']}]: ").strip() or info["base_url"]

    data["model"] = input(f"Model [{info['model']}]: ").strip() or info["model"]

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.touch(mode=0o600)
    CONFIG_PATH.chmod(0o600)  # hanya pemilik yang bisa membaca key
    CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    print("Mengetes koneksi...")
    try:
        tanya("Balas satu kata: ok")
        print("Berhasil.")
    except Exception as e:
        print(f"Gagal: {e}\nPeriksa key/model, lalu jalankan lagi: python -m core.llm --setup")

if __name__ == "__main__":
    if "--setup" in sys.argv:
        setup()
    else:
        print("Pakai: python -m core.llm --setup")
