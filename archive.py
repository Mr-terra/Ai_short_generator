"""Topic archive: every topic ever planned, written or published, so none comes back twice.

The archive is topics/archive.md (a Markdown table, editable by hand):
| Week | Ep | Topic | Subjects | Status | File |
- Subjects: comma-separated key names (mission, device, event, malware...) used to detect duplicates.
- Status: planned -> written -> published.

Usage (.venv/Scripts/python.exe archive.py ...):
  check "topic or subjects" [...]   find archived topics that look the same (exit code 1 if any)
  add WEEK EP "Topic" "Subj1, Subj2" [STATUS]   add a row (refused if it duplicates another week's topic)
  sync                              mark rows "written" for every script found in weeks/ (adds missing ones)
  publish WEEK [EP ...]             mark a week (or some episodes) as published, after the user confirms
  list [STATUS]                     print the archive
"""
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
FILE = ROOT / "topics" / "archive.md"
HEADER = """# Topic archive

> Every topic ever planned, written or published, one row each. A topic in this table is never
> used again for another episode (any status). Maintained by `archive.py`; editable by hand.
> Status: planned -> written -> published. Subjects: key names used to detect duplicates.

| Week | Ep | Topic | Subjects | Status | File |
|---|---|---|---|---|---|
"""
STOP = set("the a an of in on to and or for with by from at as is its it how why what when who your "
           "that this was were be into out up over after than one two".split())


def norm(s):
    """Lowercase words without punctuation, possessives or simple plurals ("pacemaker's" = "pacemakers")."""
    s = re.sub(r"['’]s(?![a-z])", "", s.lower())
    words = re.sub(r"[^a-z0-9]+", " ", s).split()
    return " ".join(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w for w in words)


def load():
    if not FILE.exists():
        return []
    rows = []
    for line in FILE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and re.fullmatch(r"\d{4}-W\d{2}", cells[0]):
            rows.append(dict(zip(["week", "ep", "topic", "subjects", "status", "file"], cells)))
    return rows


def save(rows):
    rows = sorted(rows, key=lambda r: (r["week"], r["ep"]))
    lines = [f"| {r['week']} | {r['ep']} | {r['topic']} | {r['subjects']} | {r['status']} | {r['file']} |"
             for r in rows]
    FILE.write_text(HEADER + "\n".join(lines) + "\n", encoding="utf-8")


def similar(text, rows):
    """Archived rows that look like the same topic as `text`."""
    t = norm(text)
    words = {w for w in t.split() if w not in STOP and len(w) > 2}
    hits = []
    for r in rows:
        why = [s for s in (norm(x) for x in r["subjects"].split(",")) if s and len(s) > 2
               and re.search(rf"\b{re.escape(s)}\b", t)]
        topic_words = {w for w in norm(r["topic"]).split() if w not in STOP and len(w) > 2}
        if words and topic_words:
            overlap = len(words & topic_words) / min(len(words), len(topic_words))
            ratio = difflib.SequenceMatcher(a=t, b=norm(r["topic"])).ratio()
            if overlap >= 0.6 or ratio >= 0.75:
                why.append(f"title {max(overlap, ratio):.0%} similar")
        if why:
            hits.append((r, why))
    return hits


def cmd_check(texts):
    rows, found = load(), False
    for text in texts:
        hits = similar(text, rows)
        found |= bool(hits)
        print(f'"{text}": ' + ("new topic" if not hits else "ALREADY IN ARCHIVE"))
        for r, why in hits:
            print(f"  - {r['week']} {r['ep']} [{r['status']}] {r['topic']}  (match: {', '.join(why)})")
    return 1 if found else 0


def cmd_add(week, ep, topic, subjects, status="planned"):
    rows = load()
    ep = f"{int(ep):02d}"
    if any(r["week"] == week and r["ep"] == ep for r in rows):
        sys.exit(f"[X] {week} {ep} already exists in the archive")
    dup = [(r, w) for r, w in similar(f"{topic} {subjects.replace(',', ' ')}", rows) if r["week"] != week]
    if dup:
        for r, why in dup:
            print(f"[X] Same topic as {r['week']} {r['ep']} [{r['status']}] {r['topic']} ({', '.join(why)})")
        sys.exit(1)
    rows.append(dict(week=week, ep=ep, topic=topic, subjects=subjects, status=status, file="-"))
    save(rows)
    print(f"[OK] {week} {ep} {topic} ({status})")
    return 0


def cmd_sync():
    rows = load()
    for f in sorted((ROOT / "weeks").glob("*/*.json")):
        week, ep = f.parent.name, f.name[:2]
        if not re.fullmatch(r"\d{4}-W\d{2}", week):  # weeks/example and other non-week folders
            continue
        rel = f.relative_to(ROOT).as_posix()
        row = next((r for r in rows if r["week"] == week and r["ep"] == ep), None)
        if row is None:
            title = json.loads(f.read_text(encoding="utf-8-sig")).get("title", f.stem)
            row = dict(week=week, ep=ep, topic=title, subjects="-", status="written", file=rel)
            rows.append(row)
            print(f"[+] {week} {ep} added from {rel}: fill its Subjects column")
        elif row["status"] == "planned" or row["file"] != rel:
            print(f"[~] {week} {ep} -> written ({rel})")
        if row["status"] != "published":
            row["status"] = "written"
        row["file"] = rel
    save(rows)
    return 0


def cmd_publish(week, eps):
    rows, n = load(), 0
    for r in rows:
        if r["week"] == week and (not eps or r["ep"] in {f"{int(e):02d}" for e in eps}):
            r["status"], n = "published", n + 1
    save(rows)
    print(f"[OK] {n} topic(s) of {week} marked published")
    return 0


def cmd_list(status=None):
    for r in load():
        if not status or r["status"] == status:
            print(f"{r['week']} {r['ep']} [{r['status']:9s}] {r['topic']}")
    return 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "check" and args:
        return cmd_check(args)
    if cmd == "add" and len(args) in (4, 5):
        return cmd_add(*args)
    if cmd == "sync":
        return cmd_sync()
    if cmd == "publish" and args:
        return cmd_publish(args[0], args[1:])
    if cmd == "list":
        return cmd_list(*args[:1])
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
