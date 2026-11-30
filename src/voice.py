"""Text-to-speech front end. Engine chosen by config.json "tts":
- "kokoro"   : Kokoro-82M in-process (default, Apache-2.0, word timestamps included)
- "voicebox" : a running Voicebox server (see voicebox/ and src/tts_voicebox.py),
               word timestamps recovered with faster-whisper
"""
import numpy as np
import soundfile as sf

SR = 24000
PAUSE = 0.25  # silence after each scene (seconds)
_pipelines = {}


def _kokoro(text, cfg):
    from kokoro import KPipeline

    lang = cfg["lang_code"]
    if lang not in _pipelines:
        _pipelines[lang] = KPipeline(lang_code=lang)
    parts, words, offset = [], [], 0.0
    for r in _pipelines[lang](text, voice=cfg["voice"], speed=cfg["speed"]):
        if r.audio is None:
            continue
        a = r.audio.cpu().numpy() if hasattr(r.audio, "cpu") else np.asarray(r.audio)
        for t in r.tokens or []:
            if t.start_ts is None or t.end_ts is None:
                continue
            start, end = offset + t.start_ts, offset + t.end_ts
            # Punctuation sticks to the previous word ("4th" + "," -> "4th,")
            if words and (not t.text.strip() or all(not c.isalnum() for c in t.text)):
                w, s, _ = words[-1]
                words[-1] = (w + t.text, s, end)
            else:
                words.append((t.text, start, end))
        parts.append(a)
        offset += len(a) / SR
    return np.concatenate(parts), SR, words


def synth(text, cfg, out_path):
    """Generate the voice for one scene and write a .wav.

    Returns (duration_s, words) where words is a list of (text, start_s, end_s)
    timed from the start of the scene.
    """
    engine = cfg.get("tts", "kokoro")
    if engine == "kokoro":
        audio, sr, words = _kokoro(text, cfg)
    elif engine == "voicebox":
        from src import tts_voicebox
        audio, sr, words = tts_voicebox.synth(text, cfg)
    else:
        raise ValueError(f'Unknown "tts" engine in config.json: {engine}')
    audio = np.concatenate([audio, np.zeros(int(PAUSE * sr))]).astype(np.float32)
    if sr != SR:  # keep one sample rate for the whole narration track
        x = np.linspace(0, len(audio) - 1, int(len(audio) * SR / sr))
        audio = np.interp(x, np.arange(len(audio)), audio).astype(np.float32)
    sf.write(out_path, audio, SR)
    return len(audio) / SR, words
