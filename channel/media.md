# Images, music, voices and licences

> Settings file: where visuals and sound come from.
> **Rule: nothing whose licence could block monetized production goes into the project.**

## Images
- Allowed sources: the NASA Image Library (downloaded automatically via `image_query`),
  your own images, or free images you download yourself (Pexels, Pixabay),
  given by their path in `image`.
- Never clips from films, series, games, press photos or brand logos.
- Avoid NASA images with embedded text (posters, captions) and red/cyan 3-D anaglyphs.
- Topics without a relevant NASA image: `"image": null` and list, in the monthly plan,
  the images to look for on Pexels (precise keywords, dark mood).
- `image_query`: 2 to 5 concrete English words (e.g. "Sojourner rover Mars").
- `image_pick` (optional): 1, 2... to take the 2nd, 3rd... NASA result.

## Music
- Only the YouTube Audio Library, files placed in `assets/music/`
  and referenced in `config.json` (`music`).
- Essential for Shorts longer than 60 s: music claimed by Content ID gets them blocked.

## Voices
- Chatterbox (current engine, Resemble AI): MIT code and MIT weights, commercial use allowed.
  It copies the timbre of `assets/voices/narrator.wav`, a clip generated with Kokoro (blend of
  bm_lewis and bm_fable, Apache-2.0), so no real person's voice is used. Its audio carries an
  inaudible Perth watermark (marks the audio as AI-generated; no effect on monetization).
  Optional multilingual extras are not installed (pykakasi is GPL).
- Kokoro: Apache-2.0 weights, preset voices, commercial use allowed.
- Voicebox: only engines whose weights allow commercial use are accepted by
  `src/tts_voicebox.py` (Kokoro, Qwen3-TTS family, LuxTTS, Chatterbox).
  OmniVoice (CC-BY-NC) and TADA (Llama community licence) are refused.
- Voice cloning: only from your own voice, or a voice you have written permission to use.
  The model's open licence covers the software, not the identity of the person whose voice is cloned.

## Fonts
- Montserrat (SIL Open Font License, `assets/fonts/OFL.txt`): free to use and redistribute.
