# AI Short Generator

A vertical short-video generator (YouTube Shorts, Reels, TikTok) driven by **Claude Code**:
Claude picks the topics, writes and fact-checks the scripts, then the project renders the videos
locally (synthetic voice, images, word-synced subtitles, editing).

The bundled example is an English-language channel about embedded software ("Neuron & Node").
Everything is configurable in `channel/` so you can build your own channel.

## What the pipeline does
1. **Voice**: [Chatterbox](https://github.com/resemble-ai/chatterbox) locally (expressive, MIT), cloning a reference clip
   made with [Kokoro](https://github.com/hexgrad/kokoro); or Kokoro alone (fast, per-word timestamps).
   Micro pauses are added between sentences automatically.
   Optional: any commercially licensed engine of [Voicebox](https://github.com/jamiepine/voicebox).
2. **Images**: automatic search and download from the [NASA Image Library](https://images.nasa.gov),
   or your own images.
3. **Rendering**: 1080×1920, slow zoom, vignette, subtitles synced word by word with the current
   word highlighted (up to 2 lines), optional music.
4. **Output**: `output/<week>/<script>/<script>.mp4` + `upload.txt` (title, description, hashtags).

## Requirements
- Windows 10/11 (the Python code is portable, but `setup.ps1` and default paths target Windows).
- **Python 3.10 to 3.12** (Kokoro does not support 3.13).
- **FFmpeg** in the PATH: `winget install Gyan.FFmpeg`.
- Recommended: an NVIDIA GPU. Without one, the voice is generated on CPU (slower).
- [Claude Code](https://claude.com/claude-code) (VS Code or terminal) to write the scripts.

## Installation
```powershell
git clone --recurse-submodules https://github.com/Mr-terra/Ai_short_generator.git
cd Ai_short_generator
powershell -ExecutionPolicy Bypass -File setup.ps1
```
Or, in Claude Code: **"Install the project"**.

`setup.ps1` also installs the Chatterbox voice engine (`chatterbox-tts` with `--no-deps`, then
`requirements-chatterbox.txt`). The first render downloads its weights (~3 GB) from Hugging Face.
Chatterbox runs best on an NVIDIA GPU; on CPU, set `"tts": "kokoro"` for speed.

## Configure your channel
| File | Edit it to… |
|---|---|
| `channel/language.json` | choose the language Claude talks to you in, and the language of the videos |
| `channel/channel.md` | name, audience, tone, duration and word count |
| `channel/domains.md` | the domains / topics covered |
| `channel/schedule.md` | the number of videos per week, the news episode |
| `channel/script-structure.md` | the narrative skeleton of the scripts |
| `channel/editorial-rules.md` | accuracy rules and preferred sources |
| `channel/media.md` | allowed sources of images, music, voices and their licences |
| `channel/publishing.json` | publishing slot of each episode (day, time, timezone) and platforms, used by `upload_pack.py`; uploads are done by hand with each platform's scheduler |
| `topics/backlog.md` | your pool of themes and topics (created from `topics/backlog.example.md` by `setup.ps1`) |
| `topics/archive.md` | every topic already planned, written or published, so none is used twice (created by `archive.py`) |
| `config.json` | voice engine, voice, speed, resolution, subtitles, music, duration bounds |

`plans/*.md`, `topics/backlog.md`, `topics/archive.md` and the scripts in `weeks/` are your channel's content:
they stay local (`.gitignore`). `plans/example-plan.md`, `topics/*.example.md` and `weeks/example/` show their format.

### `channel/language.json`
```json
{ "conversation_language": "French", "video_language": "English" }
```
The voice must speak `video_language`: `make_short.py` warns if it does not.
Kokoro voices exist for English, Spanish, French, Hindi, Italian, Japanese, Portuguese and Chinese
([voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)).

### `config.json`
| Key | Purpose |
|---|---|
| `tts` | `"chatterbox"` (default), `"kokoro"` or `"voicebox"` |
| `chatterbox_voice`, `chatterbox_exaggeration`, `chatterbox_cfg_weight`, `chatterbox_seed` | Chatterbox: reference clip whose timbre is copied (your own voice or a synthetic one only), expressiveness (0.5 = natural, higher = more animated, higher pitch), pacing/adherence to the reference, fixed seed |
| `voice`, `lang_code` | Kokoro voice (`bm_george` = British male) and language (`a` US English, `b` UK English, `e` es, `f` fr, `h` hi, `i` it, `j` ja, `p` pt-br, `z` zh) |
| `speed` | voice speed (1.0 = normal; Kokoro only) |
| `pause_marker` | silence (s) inserted by a `[pause]` marker in a narration, e.g. before the call to action |
| `sentence_pause` | micro pause (s) added automatically between sentences (`. ! ? …` followed by a new sentence); 0 = off. No pause between two very short sentences (under `sentence_pause_min_words`, default 3) so beats like "Then again. And again!" keep their rhythm |
| `voicebox_url`, `voicebox_profile`, `voicebox_engine`, `voicebox_language`, `voicebox_seed`, `voicebox_instruct` | Voicebox server, voice profile name, engine, language code, fixed seed (keeps a designed voice identical across scenes), optional delivery instruction |
| `width`, `height`, `fps` | video format |
| `zoom` | amplitude of the slow zoom on images |
| `font`, `font_size` | subtitle font (.ttf path) and size |
| `sub_max_lines`, `sub_position`, `sub_uppercase` | subtitle lines (max), vertical position (0-1), uppercase |
| `sub_color`, `sub_highlight`, `sub_box_opacity`, `sub_stroke` | text colour, current-word colour, background box opacity, outline width |
| `music`, `music_volume` | path to a track in `assets/music/` (or `null`) and its volume |
| `min_duration`, `max_duration` | duration bounds reported at render time (seconds) |

## Using it with Claude Code
Open the folder in Claude Code and ask (in your conversation language):
1. **"Plan the month"**: Claude proposes themes, topics and news items, then writes `plans/YYYY-MM.md`.
2. **"Write the scripts"**: Claude researches sources and writes `weeks/YYYY-Www/NN-slug.json`.
3. **"Review"**: critical proofreading (facts, duration, varied hooks).
4. **"Produce the month"**: renders the videos.

Claude never publishes anything itself.

## Using it without Claude
```powershell
.venv\Scripts\python.exe make_short.py weeks\example\01-pathfinder.json  # one script (the example)
.venv\Scripts\python.exe upload_pack.py 2026-12                           # upload pack of a month
.venv\Scripts\python.exe make_short.py weeks\2026-W49 weeks\2026-W50        # whole weeks
.venv\Scripts\python.exe make_short.py weeks\2026-W49 --voice am_michael    # try another Kokoro voice
```
Script format: see `CLAUDE.md`, section "Script JSON format".

## Optional: Voicebox voices
[Voicebox](https://github.com/jamiepine/voicebox) (MIT) is included as a git submodule in `voicebox/`.
1. Install Python 3.12 (`winget install -e --id Python.Python.3.12`): the Voicebox server requires exactly 3.12.
2. `powershell -ExecutionPolicy Bypass -File voicebox_server.ps1`: installs the server on first run
   (its own venv in `voicebox/backend/venv`, data in `cache/voicebox-data`) and starts it on
   http://127.0.0.1:17493. Keep this terminal open.
3. Create a voice profile (API docs at http://127.0.0.1:17493/docs), for example a voice designed
   from a description, without cloning anyone:
   ```powershell
   curl.exe -X POST http://127.0.0.1:17493/profiles -H "Content-Type: application/json" -d '{\"name\":\"Storyteller\",\"language\":\"en\",\"voice_type\":\"designed\",\"default_engine\":\"qwen_voice_design\",\"design_prompt\":\"A deep, calm British male documentary narrator\"}'
   curl.exe -X POST http://127.0.0.1:17493/models/download -H "Content-Type: application/json" -d '{\"model_name\":\"qwen-voice-design-1.7B\"}'
   ```
4. `.venv\Scripts\python.exe -m pip install -r requirements-voicebox.txt` (faster-whisper, for subtitle timing).
5. In `config.json`: `"tts": "voicebox"`, `voicebox_profile`, `voicebox_engine`, `voicebox_language`, and a fixed
   `voicebox_seed` so a designed voice stays the same on every scene.

Voicebox voices are usually slower than Kokoro at speed 1.1 (`speed` does not apply): re-measure the words per
second and adjust the word range in `channel/channel.md`.

Only engines whose weights allow commercial use are accepted: `kokoro`, `qwen`, `qwen_custom_voice`,
`qwen_voice_design`, `luxtts`, `chatterbox`, `chatterbox_turbo`. `omnivoice` (CC-BY-NC, non-commercial)
and `tada` (Llama community licence) are refused, and `voicebox_server.ps1` never installs them.

## Licences and rights
- This project: MIT (`LICENSE`).
- Montserrat font: SIL Open Font License (`assets/fonts/OFL.txt`).
- Kokoro-82M weights: Apache-2.0.
- NASA images: generally not copyrighted, but check each one (credits in `cache/images/*.txt`).
- Music: use the YouTube Audio Library or music you own the rights to. No music is shipped.
- Cloned voices: only your own voice, or one you have written permission to use.

## Structure
```
channel/      channel settings (language, identity, domains, schedule, rules, media)
topics/       topic pool (backlog.md), archive of used topics (archive.md)
plans/        monthly plans
weeks/        JSON scripts, one ISO week per folder (local); weeks/example/ is committed
src/          voice (voice.py, tts_chatterbox.py, tts_voicebox.py, timing.py), images (images.py), subtitles (subtitles.py), rendering (render.py)
voicebox/     Voicebox (git submodule, optional)
make_short.py entry point
archive.py    topic archive: check duplicates, add, sync, mark published
upload_pack.py monthly upload pack: videos renamed by slot + UPLOAD.md checklist with texts to paste
plan_month.py planning facts for a month (ISO weeks, backlog, closings used); used by the plan-month skill
.claude/skills/plan-month/  Claude Code skill: the "Plan the month" pipeline
config.json   technical settings
setup.ps1     installation
voicebox_server.ps1  Voicebox server setup + start (optional)
```
