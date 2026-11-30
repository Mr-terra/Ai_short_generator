"""Usage:
  python make_short.py weeks/2026-W49/01-pathfinder.json
  python make_short.py weeks/2026-W49 weeks/2026-W50   (all scripts in each folder)
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from src.images import fetch_nasa_image
from src.render import render
from src.voice import SR, strip_markers, synth


def make(script_path: Path, cfg):
    data = json.loads(script_path.read_text(encoding="utf-8-sig"))
    work = Path("output") / script_path.parent.name / script_path.stem
    work.mkdir(parents=True, exist_ok=True)
    print(f"\n>> {data['title']}")

    scenes, audio = [], []
    for i, sc in enumerate(data["scenes"]):
        wav = work / f"scene_{i:02d}.wav"
        dur, words = synth(sc["narration"], cfg, wav)
        audio.append(sf.read(wav, dtype="float32")[0])

        img = Path(sc["image"]) if sc.get("image") else None
        if img is None and sc.get("image_query"):
            try:
                img = fetch_nasa_image(sc["image_query"], Path("cache/images"), sc.get("image_pick", 0))
            except Exception as e:
                print(f"  [!] Scene {i}: image not found ({e})")
        if img is None:
            print(f"  [!] Scene {i}: no image, dark background used")
        scenes.append({"text": strip_markers(sc["narration"]), "duration": dur, "image": img, "words": words})
        print(f"  Scene {i}: {dur:.1f} s")

    total = sum(s["duration"] for s in scenes)
    lo, hi = cfg.get("min_duration", 0), cfg.get("max_duration", 60)
    if total > hi:
        print(f"  [!] Duration {total:.1f} s: over {hi} s, shorten the script")
    elif total < lo:
        print(f"  [!] Duration {total:.1f} s: under {lo} s, the script may be too thin")

    narration = work / "narration.wav"
    sf.write(narration, np.concatenate(audio), SR)
    out = work / f"{script_path.stem}.mp4"
    render(scenes, narration, out, cfg)

    (work / "upload.txt").write_text(
        f"TITLE:\n{data['title']}\n\nDESCRIPTION:\n{data['description']}\n\n"
        f"{' '.join(data['hashtags'])}\n", encoding="utf-8")
    print(f"  [OK] {out} ({total:.1f} s)")


# Video language (channel/language.json) -> Kokoro lang_code(s) and Voicebox language code
LANGS = {
    "english": ("ab", "en"), "spanish": ("e", "es"), "french": ("f", "fr"), "hindi": ("h", "hi"),
    "italian": ("i", "it"), "japanese": ("j", "ja"), "portuguese": ("p", "pt"), "chinese": ("z", "zh"),
    "german": ("", "de"), "korean": ("", "ko"), "russian": ("", "ru"),
}


def check_language(cfg):
    """Warn when the configured voice does not speak the video language."""
    f = Path("channel/language.json")
    if not f.exists():
        return
    lang = json.loads(f.read_text(encoding="utf-8-sig")).get("video_language", "").strip().lower()
    if lang not in LANGS:
        print(f"[!] video_language '{lang}' unknown to the checker, make sure the voice speaks it")
        return
    kokoro_codes, vb_code = LANGS[lang]
    if cfg.get("tts", "kokoro") == "kokoro" and cfg["lang_code"] not in kokoro_codes:
        hint = f"lang_code one of '{kokoro_codes}'" if kokoro_codes else 'tts "voicebox" (Kokoro has no such voice)'
        print(f"[!] Video language is {lang} but Kokoro lang_code is '{cfg['lang_code']}': use {hint}")
    if cfg.get("tts") == "voicebox" and cfg.get("voicebox_language") != vb_code:
        print(f"[!] Video language is {lang}: set voicebox_language to '{vb_code}'")
    if cfg.get("tts") == "chatterbox" and lang != "english":
        print(f'[!] Video language is {lang} but the Chatterbox engine here is English only: use tts "kokoro" or "voicebox"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+", help=".json files or week folders")
    ap.add_argument("--voice", help="override the voice from config.json (for testing)")
    ap.add_argument("--config", default="config.json", help="use another config file (for testing)")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    if args.voice:
        cfg["voice"] = args.voice

    check_language(cfg)

    scripts = []
    for t in map(Path, args.targets):
        scripts += sorted(t.glob("*.json")) if t.is_dir() else [t]
    for s in scripts:
        make(s, cfg)


if __name__ == "__main__":
    main()