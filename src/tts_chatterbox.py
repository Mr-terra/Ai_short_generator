"""Chatterbox TTS (https://github.com/resemble-ai/chatterbox, MIT code and MIT weights).

Expressive English voice that copies the timbre of a short reference clip
(config "chatterbox_voice", default assets/voices/narrator.wav, made with Kokoro, Apache-2.0).
Only clone a real person's voice with their written permission (see channel/media.md).
Output carries Resemble's inaudible Perth watermark, which does not affect monetization.
Install: see requirements-chatterbox.txt.
"""
from pathlib import Path

from src.timing import word_timestamps

_model = None
_warned_speed = False


def _load():
    global _model
    if _model is None:
        import torch
        from chatterbox.tts import ChatterboxTTS

        _model = ChatterboxTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
    return _model


def synth(text, cfg):
    import torch

    ref = Path(cfg.get("chatterbox_voice", "assets/voices/narrator.wav"))
    if not ref.exists():
        raise RuntimeError(f"Chatterbox reference voice not found: {ref}")
    model = _load()
    if cfg.get("chatterbox_seed") is not None:  # same seed = same delivery on every render
        torch.manual_seed(int(cfg["chatterbox_seed"]))
    wav = model.generate(text, audio_prompt_path=str(ref),
                         exaggeration=cfg.get("chatterbox_exaggeration", 0.5),
                         cfg_weight=cfg.get("chatterbox_cfg_weight", 0.5))
    audio = wav.squeeze().cpu().numpy()
    global _warned_speed
    if cfg.get("speed", 1.0) != 1.0 and not _warned_speed:
        print("  [i] speed is ignored by Chatterbox")
        _warned_speed = True
    return audio, model.sr, word_timestamps(audio, model.sr, text, "en")
