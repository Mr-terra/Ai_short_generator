"""Word timings for engines that do not return them (Voicebox, Chatterbox).

faster-whisper (MIT code, MIT Whisper weights) transcribes the audio with word timestamps,
then the heard words are mapped back onto the script's own words.
"""
import difflib
import re

import numpy as np

_whisper = None


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def word_timestamps(audio, sr, text, lang):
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
