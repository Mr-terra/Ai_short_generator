# Plan — December 2026 (example)

> Example of a monthly plan written by the "Plan the month" workflow (`/plan-month YYYY-MM`).
> Real plans (`plans/YYYY-MM.md`) stay local: they are in .gitignore. One week is shown here.

| Week | Dates | Theme | Domain | Sunday news |
|---|---|---|---|---|
| 2026-W49 | Nov 30 – Dec 6 | Bugs that almost lost a mission | aerospace | (news item of the previous month) |

---

## Week 2026-W49 (Nov 30 – Dec 6) — Bugs that almost lost a mission
Arc: from a bug fixed in flight to bugs that destroyed missions.

### 01 — Pathfinder: the bug that kept rebooting a spacecraft on Mars
File: `weeks/2026-W49/01-pathfinder.json` — 149 words, 7 scenes with NASA images. ✅ written

**Facts to check**
1. Landing on July 4, 1997 at Ares Vallis, with airbags.
   Sources: https://science.nasa.gov/mission/mars-pathfinder/ ·
   https://www.nasa.gov/image-article/july-4-1997-sojourner-arrives-red-planet/
2. Cause of the resets: priority inversion (high-priority bus task blocked by a low-priority
   weather task holding a mutex, itself preempted by medium-priority tasks).
   Source: Glenn Reeves (JPL) — https://www.cs.unc.edu/~anderson/teach/comp790/papers/mars_pathfinder_long_version.html
3. Fix: priority inheritance enabled on the mutex, uploaded to the spacecraft.
   Source: Mike Jones — https://www.cs.cornell.edu/courses/cs614/1999sp/papers/pathfinder.html

**Dropped**: the engineer alone overnight who reproduces the bug (second-hand, contradicted by Reeves).

**Concepts explained (conversation language)**
- Mutex : verrou qu'une seule tâche peut tenir à la fois.
- Inversion de priorité : une tâche urgente attend un verrou tenu par une tâche peu importante.

### 02 — Ariane 5 flight 501: the number too big for its box
File: `weeks/2026-W49/02-ariane-501.json`. Angle: software reused from Ariane 4 overflows
converting a 64-bit value to 16 bits. Primary source: ESA inquiry board report.
Facts / Dropped / Concepts: _to fill when writing_

### 05 — Sunday news: (title)
File: `weeks/2026-W49/05-sunday-<slug>.json`. Event, exact date, sources found, what to verify.

**Images to look for**: Pexels keywords when NASA has nothing relevant.

## Closings used
| Script | Call to action |
|---|---|
| W49-01 Pathfinder | "More near-disasters from deep space are coming. Stay close." |
