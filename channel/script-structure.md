# Script structure

> Settings file: the narrative skeleton of each episode type.
> Timings are indicative and follow the target duration in `channel.md`.

## Principle: a coherent story first
Each script is a dramatized story with one continuous thread
(mystery → stakes → mechanism → named culprit → resolution → punchline).
Each scene answers the question left by the previous one. Short sentences,
suspense before the technical reveal. An accurate but flat script must be rewritten.

## Themed episode
1. **Hook (0-3 s)**: a date, a place, a problem. Never "Did you know".
2. **Tension (3-15 s)**: what is at stake, who faces the problem.
3. **Technical explanation (15-45 s)**: 1 or 2 real technical terms, explained simply.
4. **Resolution (45-62 s)**: how it was solved or what happened.
5. **Closing (last 5-8 s)**: a memorable line + a call to follow, worded differently every time
   (see "Closing" below).

## Closing (all episode types)
- **Two beats, separated by a breath**: first the story's final line, then a `[pause]` marker,
  then the call to action. Example:
  `"The killer? A switch nobody flipped. [pause] More near-disasters from deep space are coming. Stay close."`
  `[pause]` inserts a silence of `pause_marker` seconds (`config.json`); `[pause=1.2]` sets it explicitly.
- **Never the same call to action twice in a month.** Rotate between styles, for example:
  - teaser of the next episode of the theme ("Tomorrow: the rocket that died of a number too big.");
  - callback to the hook ("July 1997. A lesson every engineer still learns.") + follow;
  - question to the viewer ("Would you have found it? Follow for the next case.");
  - promise of the series ("One mission-saving bug a day. This is just the start.");
  - quiet invitation ("If this kind of story is your thing, you know what to do.").
  Avoid stock phrases such as "Follow for more" or "Follow for the next one" as the whole CTA.
- The monthly plan keeps a **"Closings used"** list; check it before writing a new one.

## News special episode
- **Topic**: a news item from the month before the publishing month, with a real impact
  on a covered domain (new standard or regulation, major launch, incident,
  technical breakthrough, major release of a tool or an OS).
- **Sources**: at least 2, including one primary source (official release, agency,
  standards body, technical publication). No rumours or leaks.
- **Date**: check that the event happened in the target month; give the exact date in the description.
- **Structure**: the announcement (0-5 s) → why it matters (5-20 s) → the technical explanation
  (20-50 s) → what changes next (50-62 s) → varied closing (last 5-8 s).
- **Writing**: fully rephrase, never copy sentences from articles. Factual tone,
  no sensationalism, no opinions on political topics.
- **Images**: never press photos from companies or media. NASA/ESA if relevant,
  otherwise `"image": null` and Pexels keywords in the plan.
