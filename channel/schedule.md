# Publishing schedule

> Settings file: how many videos, when, and which special episodes.

## Planning unit
The month, split into ISO weeks (`weeks/YYYY-Www/`).

## One week = 5 Shorts
- **Episodes 01 to 04 — themed**: a theme shared by the week, true stories.
  Files `01-<slug>.json` to `04-<slug>.json`.
- **Episode 05 — news special (Sunday)**: a notable news item from the previous month.
  Does not need to follow the week's theme. File `05-sunday-<slug>.json`.
  Detailed rules in `script-structure.md`.

To disable the news episode, delete the "Episode 05" line above.
