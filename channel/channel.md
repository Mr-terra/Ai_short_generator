# Channel — identity and format

> Settings file. Edit it to adapt the generator to your own channel.
> Claude re-reads it before every workflow.

## Name
Neuron & Node

## Languages
Set in `channel/language.json`:
- `conversation_language`: the language Claude uses to talk to you.
- `video_language`: the language of scripts, titles, descriptions and the voice-over.
  The voice in `config.json` must speak it (`make_short.py` warns otherwise).

## User profile
- Level in the field: beginner.
- When Claude introduces a technical concept in a script, it also explains it in one sentence,
  in the conversation language, in the monthly plan.

## Platforms
YouTube Shorts first, then TikTok, Instagram Reels, Facebook.

## Audience
General public curious about tech. At most one more advanced video per week.

## Tone
British documentary narration, dark and cinematic. Dramatized but accurate.
Tell a true story with suspense, then explain the technology.

## Format
- Vertical 9:16.
- Target duration: **55 to 75 seconds** (also enforced in `config.json`: `min_duration`, `max_duration`).
- Length: **130 to 170 words** for the current voice and speed in `config.json`
  (Chatterbox, narrator.wav reference, exaggeration 0.5, sentence pauses 0.3 s
  ≈ 2.4 words/s: Pathfinder, 149 words = 62.3 s). If you change the voice or the speed,
  recompute: words ≈ duration × rate measured on a render.
- 5 to 7 scenes per script, one idea per scene.
