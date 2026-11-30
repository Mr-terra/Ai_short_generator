"""Text-to-speech front end. Engine chosen by config.json "tts":
- "kokoro"   : Kokoro-82M in-process (default, Apache-2.0, word timestamps included)
- "voicebox" : a running Voicebox server (see voicebox/ and src/tts_voicebox.py),
               word timestamps recovered with faster-whisper
- "chatterbox": Chatterbox in-process (MIT), expressive voice cloned from a reference clip,
               word timestamps recovered with faster-whisper (src/tts_chatterbox.py)
"""
import re

import numpy as np
import soundfile as sf

SR = 24000
PAUSE = 0.25  # silence after each scene (seconds)
# "[pause]" or "[pause=1.2]" inside a narration inserts a silence (default: config "pause_marker").
PAUSE_RE = re.compile(r"\[pause(?:=([\d.]+))?\]", re.I)
# End of sentence (. ! ? …) followed by a new sentence: gets an automatic micro pause
# (config "sentence_pause", seconds). Engines alone barely breathe between short sentences.
SENTENCE_END_RE = re.compile(r"(\S+[.!?…]+[\"'”’)]*)\s+(?=[\"“‘(]?[A-Z0-9])")
ABBREVIATIONS = {"mr.", "mrs.", "ms.", "dr.", "st.", "vs.", "no.", "jr.", "sr.", "prof.", "e.g.", "i.e."}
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


def strip_markers(text):
    """Narration text without [pause] markers (for subtitles fallback and word counts)."""
    return " ".join(PAUSE_RE.sub(" ", text).split())


def add_sentence_pauses(text, cfg):
    """Insert "[pause=X]" between sentences (X = config "sentence_pause"; 0 or missing = off).

    Between two very short sentences (both under "sentence_pause_min_words", default 3) there is
    no pause, to keep rapid-fire beats like "Then again. And again!" in rhythm; the pause comes
    after the last one.
    """
    gap = cfg.get("sentence_pause", 0)
    if not gap:
        return text
    min_words = cfg.get("sentence_pause_min_words", 3)
    cuts = [m for m in SENTENCE_END_RE.finditer(text)
            if m.group(1).lower().lstrip("\"'“‘(") not in ABBREVIATIONS]
    bounds = [0] + [m.end() for m in cuts]
    ends = [m.end(1) for m in cuts] + [len(text)]
    # word count of each sentence, ignoring text before a [pause] marker inside it
    sizes = [len(PAUSE_RE.split(text[a:b])[-1].split()) for a, b in zip(bounds, ends)]
    out = []
    for i, m in enumerate(cuts):
        out.append(text[bounds[i]:m.end(1)])
        short_pair = sizes[i] < min_words and sizes[i + 1] < min_words
        out.append(" " if short_pair else f" [pause={gap}] ")
    out.append(text[bounds[-1]:])
    return "".join(out)


def _engine(cfg):
    engine = cfg.get("tts", "kokoro")
    if engine == "kokoro":
        return _kokoro
    if engine == "voicebox":
        from src import tts_voicebox
        return tts_voicebox.synth
    if engine == "chatterbox":
        from src import tts_chatterbox
        return tts_chatterbox.synth
    raise ValueError(f'Unknown "tts" engine in config.json: {engine}')


def _resample(audio, sr):
    if sr == SR:
        return audio
    x = np.linspace(0, len(audio) - 1, int(len(audio) * SR / sr))
    return np.interp(x, np.arange(len(audio)), audio).astype(np.float32)


def _trim(audio, words, keep=0.06, threshold=0.01):
    """Cut the engine's own leading/trailing silence (Kokoro pads ~0.35 s / ~0.55 s per call),
    so pauses come only from [pause] markers and sentence_pause. Word times are shifted."""
    loud = np.where(np.abs(audio) > threshold)[0]
    if not len(loud):
        return audio, words
    a = max(0, loud[0] - int(keep * SR))
    b = min(len(audio), loud[-1] + int(keep * SR))
    shift, end = a / SR, (b - a) / SR
    words = [(t, max(0.0, s - shift), min(end, e - shift)) for t, s, e in words]
    return audio[a:b], words


def synth(text, cfg, out_path):
    """Generate the voice for one scene and write a .wav.

    Returns (duration_s, words) where words is a list of (text, start_s, end_s)
    timed from the start of the scene.
    """
    fn = _engine(cfg)
    text = add_sentence_pauses(text, cfg)
    # Split on [pause] markers: parts are spoken separately, with a silence in between
    pieces, pauses, last = [], [], 0
    for m in PAUSE_RE.finditer(text):
        pieces.append(text[last:m.start()])
        pauses.append(float(m.group(1)) if m.group(1) else cfg.get("pause_marker", 0.9))
        last = m.end()
    pieces.append(text[last:])

    chunks, words, offset = [], [], 0.0
    for i, piece in enumerate(pieces):
        if piece.strip():
            audio, sr, w = fn(piece.strip(), cfg)
            audio, w = _trim(_resample(audio.astype(np.float32), sr), w)
            words += [(t, s + offset, e + offset) for t, s, e in w]
            chunks.append(audio)
            offset += len(audio) / SR
        gap = pauses[i] if i < len(pauses) else PAUSE
        chunks.append(np.zeros(int(gap * SR), dtype=np.float32))
        offset += gap
    audio = np.concatenate(chunks)
    sf.write(out_path, audio, SR)
    return len(audio) / SR, words
