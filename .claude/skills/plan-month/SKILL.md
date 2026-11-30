---
name: plan-month
description: Plan a publishing month of Shorts (themes, topics, news candidates) and write plans/YYYY-MM.md. Use when the user asks to plan a month, generate the month's topics, or "Plan the month" (any language). Argument: YYYY-MM (default: next month, or the current one if it has not started being planned).
---

# Plan the month

Project pipeline for the CLAUDE.md workflow "Plan the month". Talk to the user in
`conversation_language` (`channel/language.json`).

## 1. Gather the facts
1. Run `.venv/Scripts/python.exe plan_month.py YYYY-MM`. It prints the ISO weeks of the month
   (a week belongs to the month holding its Thursday), the scripts already written, the backlog
   themes with archived topics flagged (`topics/archive.md`), the backlog health and the closings already used.
2. Re-read `channel/channel.md`, `channel/domains.md`, `channel/schedule.md`,
   `channel/editorial-rules.md`, `channel/script-structure.md`.
   If one is empty or missing, stop and ask the user to fill it.

## 2. Themes and topics
- One theme per ISO week, 4 themed topics (episodes 01-04) per `channel/schedule.md`.
  Keep themes and topics already started (existing `weeks/` scripts).
- Variety (`channel/domains.md`): no two consecutive weeks in the same domain; one domain at most
  2 weeks in the month. At most one "(advanced)" topic per week (`channel/channel.md`).
- Never a topic already in `topics/archive.md` (planned, written or published). Check every
  candidate, news items included: `.venv/Scripts/python.exe archive.py check "topic" "other topic"`.
- Order topics inside a week as a small arc (easiest hook first, advanced one last or 3rd).
- Seasonal fit is a bonus (holidays, anniversaries of the events, launches), never at the cost of variety.
- Quick-check each topic: a true story with suspense and a technical core, at least 2 reliable
  sources likely to exist (`channel/editorial-rules.md`). Swap topics that are thin.
- If the backlog drops under 5 themes after this month, propose new themes (4 topics each, same
  format, domain in parentheses) to add to `topics/backlog.md`.

## 3. News candidates (if `channel/schedule.md` has a news episode)
- Research the month before the publishing month with WebSearch (several searches in one turn:
  one per covered domain, plus "standard/regulation", "launch", "incident", "OS/tool release").
- Propose (number of weeks + 2) to (number of weeks + 4) candidates: what, exact date, why it
  matters for the channel's angle, primary source + one other source.
- Keep only events dated inside that month; no rumours or leaks; no political opinions.

## 4. Propose, then wait
Present to the user, in `conversation_language`, compactly:
- a table: week, dates, theme, domain, the 4 topics (advanced flagged);
- the news candidates (numbered) with a suggested pick per Sunday;
- new backlog themes, if any.
**Wait for validation before writing any file.**

## 5. After validation
1. Write `plans/YYYY-MM.md` (keep what already exists in it, e.g. finished scripts' notes and the
   "Closings used" table). Per week: theme, dates, then for each episode a header
   `### NN — title` with the target file `weeks/YYYY-Www/NN-slug.json` and the fields
   "Facts to check", "Dropped", "Concepts explained" left as `_to fill when writing_`.
   Add "Images to look for" where NASA has nothing relevant.
2. Archive every planned topic (themed and news):
   `.venv/Scripts/python.exe archive.py add YYYY-Www NN "Topic" "Key subject, other key subject"`.
   Subjects = proper names of the mission, device, event, malware... (they drive duplicate detection).
   A refusal means a duplicate: pick another topic.
3. Update `topics/backlog.md`: add validated new themes; mark planned topics with `📅 YYYY-Www`.
4. Commit: "Plan YYYY-MM: themes, topics and news picks" (CLAUDE.md git rules). Do not push.
5. Suggest the next step: "Write the scripts" for the first week.
