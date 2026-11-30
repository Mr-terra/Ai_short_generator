"""Monthly upload pack: everything needed to schedule the month's videos by hand.

Nothing is published automatically: you upload and schedule the videos yourself with each
platform's own scheduler (YouTube Studio, TikTok Studio, Meta Business Suite for Facebook and
Instagram). This avoids developer accounts, API audits and any automated access to the sites.

Usage: .venv/Scripts/python.exe upload_pack.py YYYY-MM

Creates output/upload/YYYY-MM/:
- the rendered videos, renamed by publishing slot (e.g. "2026-12-01_Tue-18h00_02-ariane-501.mp4");
- UPLOAD.md: for each video, its slot (channel/publishing.json), title, description and hashtags
  per platform, ready to copy, with a checkbox per platform.
Once a video is online everywhere, mark it published: archive.py publish YYYY-Www NN
"""
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import plan_month

ROOT = Path(__file__).parent
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def slot_time(week, ep, cfg):
    """Datetime of an episode's slot: ISO week + "<day> HH:MM" from channel/publishing.json."""
    spec = cfg["slots"].get(ep)
    if not spec:
        return None
    day, hm = spec.lower().split()
    year, w = map(int, re.fullmatch(r"(\d{4})-W(\d{2})", week).groups())
    date = dt.date.fromisocalendar(year, w, DAYS.index(day) + 1)
    h, m = map(int, hm.split(":"))
    return dt.datetime(date.year, date.month, date.day, h, m, tzinfo=ZoneInfo(cfg["timezone"]))


def captions(d):
    tags = d.get("hashtags", [])
    short_tags = [t for t in tags if t.lower() != "#shorts"]
    return {
        "YouTube": {"Title": d["title"], "Description": d["description"] + "\n\n" + " ".join(tags)},
        "TikTok": {"Caption": d["title"] + "\n\n" + " ".join(short_tags)},
        "Facebook": {"Caption": d["title"] + "\n\n" + d["description"] + "\n\n" + " ".join(short_tags)},
        "Instagram": {"Caption": d["title"] + "\n\n" + d["description"] + "\n\n" + " ".join(short_tags)},
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d{2}", sys.argv[1]):
        sys.exit(__doc__)
    month = sys.argv[1]
    year, mon = map(int, month.split("-"))
    cfg = json.loads((ROOT / "channel" / "publishing.json").read_text(encoding="utf-8"))
    now = dt.datetime.now(ZoneInfo(cfg["timezone"]))
    out = ROOT / "output" / "upload" / month
    out.mkdir(parents=True, exist_ok=True)

    entries, missing = [], []
    for week, _, _ in plan_month.iso_weeks(year, mon):
        for script in sorted((ROOT / "weeks" / week).glob("*.json")):
            ep, slug = script.stem[:2], script.stem
            video = ROOT / "output" / week / slug / f"{slug}.mp4"
            when = slot_time(week, ep, cfg)
            if not video.exists():
                missing.append(f"{week}/{slug}")
                continue
            if when is None:
                missing.append(f"{week}/{slug} (no slot for episode {ep} in channel/publishing.json)")
                continue
            name = f"{when:%Y-%m-%d}_{when:%a}-{when:%H}h{when:%M}_{slug}.mp4"
            target = out / name
            if not target.exists() or target.stat().st_size != video.stat().st_size:
                shutil.copy2(video, target)
            d = json.loads(script.read_text(encoding="utf-8-sig"))
            entries.append((when, week, ep, name, d))

    entries.sort(key=lambda e: e[0])
    lines = [f"# Upload pack — {month}", "",
             f"Timezone: {cfg['timezone']}. Schedule each video at its slot with the platform's own scheduler",
             "(YouTube Studio, TikTok Studio, Meta Business Suite for Facebook + Instagram).",
             f"YouTube settings: {cfg.get('youtube_settings', '-')}",
             "When a video is online everywhere: `.venv/Scripts/python.exe archive.py publish <week> <ep>`.", ""]
    if missing:
        lines += ["**Not rendered yet** (run make_short.py, then rebuild this pack):", ""]
        lines += [f"- {m}" for m in missing] + [""]
    for when, week, ep, name, d in entries:
        late = "  ⚠️ slot already past" if when < now else ""
        lines += ["---", "", f"## {when:%a %d %b %Y, %H:%M} — {d['title']}{late}", "",
                  f"File: `{name}` · {week} episode {ep}", "",
                  " · ".join(f"- [ ] {p}" if i == 0 else f"[ ] {p}" for i, p in enumerate(cfg["platforms"])), ""]
        for platform, fields in captions(d).items():
            if platform not in cfg["platforms"]:
                continue
            lines.append(f"**{platform}**")
            for field, text in fields.items():
                lines += [f"{field}:", "```", text, "```"]
            lines.append("")
    (out / "UPLOAD.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] {len(entries)} video(s) in {out.relative_to(ROOT)} (checklist: UPLOAD.md)")
    for m in missing:
        print(f"  [!] not rendered: {m}")
    late = [e for e in entries if e[0] < now]
    if late:
        print(f"  [!] {len(late)} slot(s) already past: publish them now or pick new times")


if __name__ == "__main__":
    main()
