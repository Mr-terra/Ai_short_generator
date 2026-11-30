import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFont

from src import subtitles

FADE = 0.2  # fade from black at the start of each scene (seconds)


def _cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * s)), max(h, round(img.height * s))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def _background(path, W, H, zoom):
    bw, bh = round(W * zoom), round(H * zoom)
    if path and Path(path).exists():
        img = _cover(Image.open(path).convert("RGB"), bw, bh)
        img = ImageEnhance.Color(img).enhance(0.7)        # desaturated colors
        img = ImageEnhance.Brightness(img).enhance(0.65)  # darker image
        return img
    # No image: dark blueish gradient
    grad = np.linspace(28, 6, bh, dtype=np.float32)[:, None, None] * np.array([0.6, 0.7, 1.0])
    return Image.fromarray(np.broadcast_to(grad, (bh, bw, 3)).astype(np.uint8))


def _shade_mask(W, H):
    """Vignette + darker bottom so subtitles stay readable."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    vignette = 1 - np.clip((d - 0.55) / 0.9, 0, 1) * 0.75
    bottom = 1 - np.clip((y / H - 0.5) / 0.5, 0, 1) * 0.45
    return (vignette * bottom)[:, :, None]


def render(scenes, narration_wav, out_path, cfg):
    W, H, fps, zoom = cfg["width"], cfg["height"], cfg["fps"], cfg["zoom"]
    try:
        font = ImageFont.truetype(cfg["font"], cfg["font_size"])
    except OSError:
        print(f"  [!] Font not found: {cfg['font']}, falling back to Arial Bold")
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", cfg["font_size"])
    mask = _shade_mask(W, H)

    # Prepare backgrounds and subtitle timing
    t0 = 0.0
    for sc in scenes:
        sc["start"] = t0
        t0 += sc["duration"]
        sc["bg"] = _background(sc["image"], W, H, zoom)
        words = sc.get("words") or subtitles.proportional_words(sc["text"], sc["duration"])
        sc["subs"] = subtitles.build(words, sc["start"], sc["start"] + sc["duration"], font, cfg, W, H)

    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", str(narration_wav)]
    if cfg.get("music"):
        cmd += ["-stream_loop", "-1", "-i", cfg["music"], "-filter_complex",
                f"[2:a]volume={cfg['music_volume']}[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_path)]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    si = 0
    for f in range(round(t0 * fps)):
        t = f / fps
        while si < len(scenes) - 1 and t >= scenes[si + 1]["start"]:
            si += 1
        sc = scenes[si]
        p = (t - sc["start"]) / sc["duration"]
        q = p if si % 2 == 0 else 1 - p  # alternate zoom in / zoom out
        bw, bh = sc["bg"].size
        cw, ch = bw - (bw - W) * q, bh - (bh - H) * q
        left, top = (bw - cw) / 2, (bh - ch) / 2
        frame = sc["bg"].resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))
        arr = np.asarray(frame, dtype=np.float32) * mask * min(1.0, (t - sc["start"]) / FADE)
        frame = Image.fromarray(arr.astype(np.uint8))
        for a, b, img, y in sc["subs"]:
            if a <= t < b:
                frame.paste(img, (0, y), img)
                break
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg failed")