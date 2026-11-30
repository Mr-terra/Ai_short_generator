"""Voicebox client (https://github.com/jamiepine/voicebox, MIT).

Requires a running Voicebox server (desktop app, or `python -m backend.main` from voicebox/).
Only engines whose model weights allow commercial use are accepted, so a monetized
channel can never be blocked by a licence (see channel/media.md).
"""
import difflib
import io
import json
import re
import urllib.error
import urllib.request

import numpy as np
import soundfile as sf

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

_whisper = None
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


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def _timestamps(audio, sr, text, lang):
    """Word timings with faster-whisper, mapped back onto the script's own words."""
    global _whisper
    from faster_whisper import WhisperModel  # MIT, Whisper weights MIT

    if _whisper is None:
        _whisper = WhisperModel("small", device="cpu", compute_type="int8")
    mono = audio if audio.ndim == 1 else audio.mean(axis=1)
    if sr != 16000:
        x = np.linspace(0, len(mono) - 1, int(len(mono) * 16000 / sr))
        mono = np.interp(x, np.arange(len(mono)), mono)
    segs, _ = _whisper.transcribe(mono.astype(np.float32), language=lang, word_timestamps=True)
    heard = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or [])]

    script = text.split()
    times = [None] * len(script)
    sm = difflib.SequenceMatcher(a=[_norm(w) for w in script], b=[_norm(h[0]) for h in heard],
                                 autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = heard[blk.b + k][1:]
    # Fill words whisper misheard by interpolating between known neighbours
    total = len(mono) / 16000
    known = [i for i, t in enumerate(times) if t]
    for i, t in enumerate(times):
        if t:
            continue
        prev = max((k for k in known if k < i), default=None)
        nxt = min((k for k in known if k > i), default=None)
        a = times[prev][1] if prev is not None else 0.0
        b = times[nxt][0] if nxt is not None else total
        lo = prev if prev is not None else -1
        hi = nxt if nxt is not None else len(script)
        step = (b - a) / (hi - lo)
        times[i] = (a + step * (i - lo - 1), a + step * (i - lo))
    return [(w, s, e) for w, (s, e) in zip(script, times)]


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
    return audio, sr, _timestamps(audio, sr, text, lang)
