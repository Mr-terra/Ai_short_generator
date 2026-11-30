"""Planning helper for the "Plan the month" workflow: facts, not editorial choices.

Usage: .venv/Scripts/python.exe plan_month.py YYYY-MM

Prints, for the publishing month:
- its ISO weeks (a week belongs to the month that contains its Thursday), with dates;
- scripts that already exist in weeks/;
- the backlog themes still available (topics already in topics/archive.md are flagged);
- backlog health (fewer than 5 themes left after this month = expand it);
- the "Closings used" already recorded in plans/YYYY-MM.md;
- the news month to research for the Sunday episodes (the month before).
Claude reads this output, then proposes themes and topics (see .claude/skills/plan-month).
"""
import datetime as dt
import re
import sys
from pathlib import Path

import archive

ROOT = Path(__file__).parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def iso_weeks(year, month):
    """ISO weeks whose Thursday falls in the month: [(label, monday, sunday)]."""
    d = dt.date(year, month, 1)
    d -= dt.timedelta(days=d.weekday())  # Monday of the week holding the 1st
    weeks = []
    while True:
        thursday = d + dt.timedelta(days=3)
        if thursday.year > year or (thursday.year == year and thursday.month > month):
            break
        if thursday.month == month:
            y, w, _ = thursday.isocalendar()
            weeks.append((f"{y}-W{w:02d}", d, d + dt.timedelta(days=6)))
        d += dt.timedelta(days=7)
    return weeks


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def backlog_themes():
    """[(theme, domain, [(topic, advanced, written)])] from topics/backlog.md."""
    f = ROOT / "topics" / "backlog.md"
    if not f.exists():
        sys.exit("[X] topics/backlog.md is missing: copy topics/backlog.example.md to it, then edit the themes.")
    themes = []
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"##\s+(.+?)\s*(?:\(([^)]+)\))?\s*$", line)
        if m:
            themes.append((m.group(1), m.group(2) or "?", []))
        elif line.startswith("- ") and themes:
            t = line[2:].strip()
            written = "✅" in t
            t = re.sub(r"s*✅.*$", "", t)
            themes[-1][2].append((t, "(advanced)" in t, written))
    return themes


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d{2}", sys.argv[1]):
        sys.exit(__doc__)
    year, month = map(int, sys.argv[1].split("-"))
    weeks = iso_weeks(year, month)
    prev = dt.date(year, month, 1) - dt.timedelta(days=1)

    print(f"# {MONTHS[month - 1]} {year}: {len(weeks)} ISO weeks\n")
    for label, mon, sun in weeks:
        folder = ROOT / "weeks" / label
        files = sorted(p.name for p in folder.glob("*.json")) if folder.exists() else []
        print(f"- {label}: {mon:%a %d %b} -> {sun:%a %d %b} (Sunday news episode: {sun:%d %b})"
              + (f" | existing: {', '.join(files)}" if files else ""))

    archived = archive.load()
    themes = backlog_themes()
    this_month = {label for label, _, _ in weeks}
    taken = [name for name, _, topics in themes
             if any(m not in this_month for t, _, _ in topics for m in re.findall(r"📅\s*(\S+)", t))]
    print(f"\n# Backlog: {len(themes)} themes ({len(taken)} already planned in another month)\n")
    for name, domain, topics in themes:
        print(f"## {name} [{domain}] ({len(topics)} topics)" + (" ALREADY PLANNED" if name in taken else ""))
        for t, adv, written in topics:
            hits = archive.similar(t, archived)
            flag = "".join(f" ARCHIVED {r['week']}-{r['ep']} [{r['status']}]" for r, _ in hits)
            flag += " (script written)" if written and not hits else ""
            print(f"  - {t}{flag}")
    left = len(themes) - len(taken) - len(weeks)
    if left < 5:
        print(f"\n[!] Only {max(left, 0)} themes would remain after this month: expand topics/backlog.md "
              f"(rule: at least 5 themes).")

    plan = ROOT / "plans" / f"{year}-{month:02d}.md"
    if plan.exists():
        txt = plan.read_text(encoding="utf-8")
        closings = re.findall(r"^\|\s*(W\d+-\d+[^|]*)\|\s*(.+?)\s*\|$", txt, re.M)
        print(f"\n# Existing plan {plan.relative_to(ROOT)}: {len(closings)} closings used")
        for who, cta in closings:
            print(f"  - {who.strip()}: {cta}")
    print(f"\n# News episodes: research {MONTHS[prev.month - 1]} {prev.year} "
          f"({len(weeks)} Sunday episodes -> propose {len(weeks) + 2} to {len(weeks) + 4} candidates)")


if __name__ == "__main__":
    main()
