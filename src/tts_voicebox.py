"""Voicebox client (https://github.com/jamiepine/voicebox, MIT).

Requires a running Voicebox server (desktop app, or `python -m backend.main` from voicebox/).
Only engines whose model weights allow commercial use are accepted, so a monetized
channel can never be blocked by a licence (see channel/media.md).
"""
import io
import json
import urllib.error
import urllib.request

import soundfile as sf

from src.timing import word_timestamps

# Engine -> licence of its weights (per Voicebox README). Anything else is refused.
COMMERCIAL_OK = {
    "kokoro": "Apache-2.0",
    "qwen": "Apache-2.0",
    "qwen_custom_voice": "Apache-2.0",
    "qwen_voice_design": "Apache-2.0",
    "luxtts": "Apache-2.0",
    "chatterbox": "MIT",
    "chatterbox_turbo": "MIT",
}
# Refused: "omnivoice" (CC-BY-NC, non-commercial), "tada" (Llama community licence, extra terms).

_warned_speed = False


def _url(cfg, path):
    return cfg.get("voicebox_url", "http://127.0.0.1:17493").rstrip("/") + path


def _request(cfg, path, payload=None, timeout=600):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(_url(cfg, path), data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Voicebox {path}: HTTP {e.code} {e.read()[:300]!r}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Voicebox server unreachable at {_url(cfg, '')} ({e.reason}). "
                           "Start the Voicebox app (or its backend) first.") from None


def _profile_id(cfg):
    want = cfg["voicebox_profile"]
    profiles = json.loads(_request(cfg, "/profiles", timeout=30))
    for p in profiles:
        if p.get("id") == want or str(p.get("name", "")).lower() == want.lower():
            return p["id"]
    names = ", ".join(p.get("name", "?") for p in profiles) or "none"
    raise RuntimeError(f'Voicebox profile "{want}" not found. Available: {names}')


def synth(text, cfg):
    engine = cfg.get("voicebox_engine", "qwen")
    if engine not in COMMERCIAL_OK:
        raise RuntimeError(f'Voicebox engine "{engine}" is not allowed: its licence may block '
                           f"monetization. Use one of: {', '.join(COMMERCIAL_OK)}")
    lang = cfg.get("voicebox_language", "en")
    payload = {"profile_id": _profile_id(cfg), "text": text, "language": lang, "engine": engine}
    if cfg.get("voicebox_seed") is not None:  # same seed = same designed voice on every scene
        payload["seed"] = int(cfg["voicebox_seed"])
    if cfg.get("voicebox_instruct"):
        payload["instruct"] = cfg["voicebox_instruct"]
    wav = _request(cfg, "/generate/stream", payload)
    audio, sr = sf.read(io.BytesIO(wav), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    global _warned_speed
    if cfg.get("speed", 1.0) != 1.0 and not _warned_speed:
        print("  [i] speed is ignored by Voicebox engines")
        _warned_speed = True
    return audio, sr, word_timestamps(audio, sr, text, lang)
