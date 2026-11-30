"""Word-synced subtitles: up to N lines, current word highlighted, on a translucent box."""
from PIL import Image, ImageDraw, ImageFilter

SUB_LEAD = 0.05  # show each word a hair before it is spoken (seconds)
SENTENCE_END = ".!?"
SOFT_BREAK = ",;:"


def _hex(c, alpha=255):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def _style(cfg):
    return {
        "color": _hex(cfg.get("sub_color", "#FFFFFF")),
        "highlight": _hex(cfg.get("sub_highlight", "#FFC23D")),
        "box_alpha": round(255 * cfg.get("sub_box_opacity", 0.55)),
        "max_lines": cfg.get("sub_max_lines", 2),
        "center_y": cfg.get("sub_position", 0.64),
        "upper": cfg.get("sub_uppercase", True),
        "stroke": cfg.get("sub_stroke", 4),
        "margin": 90,   # horizontal margin of the text block (px)
        "pad_x": 36,
        "pad_y": 22,
    }


def _wrap(tokens, font, max_w, space):
    """Greedy word wrap on pixel widths. Returns a list of lines (lists of token indices)."""
    lines, cur, cur_w = [], [], 0.0
    for i, t in enumerate(tokens):
        w = font.getlength(t)
        if cur and cur_w + space + w > max_w:
            lines.append(cur)
            cur, cur_w = [], 0.0
        cur_w += (space if cur else 0) + w
        cur.append(i)
    if cur:
        lines.append(cur)
    return lines


def _group(words, font, st, W):
    """Split timed words into on-screen groups that fit in max_lines."""
    max_w = W - 2 * st["margin"] - 2 * st["pad_x"]
    space = font.getlength(" ")
    disp = lambda w: w.upper() if st["upper"] else w
    groups, cur = [], []
    for w in words:
        trial = cur + [w]
        if cur and len(_wrap([disp(x[0]) for x in trial], font, max_w, space)) > st["max_lines"]:
            groups.append(cur)
            trial = [w]
        cur = trial
        last = w[0][-1]
        if last in SENTENCE_END or (last in SOFT_BREAK and len(cur) >= 4):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def _draw(tokens, highlight, font, st, W):
    max_w = W - 2 * st["margin"] - 2 * st["pad_x"]
    space = font.getlength(" ")
    lines = _wrap(tokens, font, max_w, space)
    asc, desc = font.getmetrics()
    line_h = round((asc + desc) * 1.12)
    widths = [sum(font.getlength(tokens[i]) for i in ln) + space * (len(ln) - 1) for ln in lines]
    block_w = max(widths) + 2 * st["pad_x"]
    block_h = line_h * len(lines) + 2 * st["pad_y"]
    img = Image.new("RGBA", (W, block_h + 20), (0, 0, 0, 0))

    # Translucent rounded box
    x0 = (W - block_w) / 2
    box = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(box).rounded_rectangle(
        (x0, 0, x0 + block_w, block_h), radius=28, fill=(0, 0, 0, st["box_alpha"]))
    img.alpha_composite(box)

    # Soft drop shadow, then text with a thin outline
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    text = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ds, dt = ImageDraw.Draw(shadow), ImageDraw.Draw(text)
    for li, ln in enumerate(lines):
        x = (W - widths[li]) / 2
        y = st["pad_y"] + li * line_h
        for i in ln:
            fill = st["highlight"] if i == highlight else st["color"]
            ds.text((x + 4, y + 6), tokens[i], font=font, fill=(0, 0, 0, 200))
            dt.text((x, y), tokens[i], font=font, fill=fill,
                    stroke_width=st["stroke"], stroke_fill=(0, 0, 0, 255))
            x += font.getlength(tokens[i]) + space
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(text)
    return img


def proportional_words(text, duration):
    """Fallback when the TTS gives no timestamps: spread words by length."""
    toks = text.split()
    speech = max(duration - 0.25, 0.1)
    total = sum(len(t) + 2 for t in toks)
    out, acc = [], 0.0
    for t in toks:
        d = speech * (len(t) + 2) / total
        out.append((t, acc, acc + d))
        acc += d
    return out


def build(words, scene_start, scene_end, font, cfg, W, H):
    """Return [(t_start, t_end, rgba_image, y)] for one scene, one entry per spoken word."""
    st = _style(cfg)
    out = []
    groups = _group(words, font, st, W)
    for g, grp in enumerate(groups):
        tokens = [w.upper() if st["upper"] else w for w, _, _ in grp]
        group_end = (scene_start + groups[g + 1][0][1] - SUB_LEAD) if g + 1 < len(groups) else scene_end
        for k, (_, s, _) in enumerate(grp):
            a = max(scene_start + s - SUB_LEAD, scene_start)
            b = scene_start + grp[k + 1][1] - SUB_LEAD if k + 1 < len(grp) else group_end
            img = _draw(tokens, k, font, st, W)
            out.append((a, b, img, round(H * st["center_y"] - img.height / 2)))
    return out
