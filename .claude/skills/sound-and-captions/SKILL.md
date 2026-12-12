---
name: sound-and-captions
description: Natural sound, music, ducking, loudness, captions and live counters for the finishing step (studio/finish.py).
---
# Sound and captions

Implemented in `studio/finish.py`; EDL fields are documented in its docstring.

## Sound
- The camera records stereo 48 kHz AAC. Wind roar is part of flying: keep it for launch / speed, drop it for
  calm sections or duck it under music. A shot with `speed != 1` is silent (no pitch-shifting).
- Every shot boundary gets a short fade (no pops); transitions with `trans_in` overlap the audio too.
- Loudness: master to -14 LUFS integrated, true peak -1.5 dBFS (`loudnorm`). `review` reports both.
- Music: drop licensed or royalty-free files in `music/` (git-ignored) and name them in the EDL `master.music`.
  Ducking is sidechain compression (natural sound ducks the music... or reverse: check mix numbers, you cannot
  listen). Find beats with librosa (`librosa.beat.beat_track`) and snap cut times to beats +- 80 ms *only if*
  the picture also wants the cut. Record the licence in `work/pieces/<piece>.md`. Without music say so.
- Never use a track you cannot name the licence of. Trending sounds on Instagram are licensed inside the app:
  suggest "add trending audio at upload" instead of baking it in.

## Captions (drawtext, textfile based)
- Text goes through a text file (any Unicode, no filter escaping). Fields: `text`, `t`, `dur` (output timeline),
  `y` (fraction of height), `size`, `font` (segoeuib default, impact, bahn), `counter {from,to,fmt,over}`.
- Phone-size test: 1080x1920 frame viewed at ~6 cm wide; a 72 px caption is the smallest comfortable body text,
  hero numbers 130-170 px. Keep inside the safe zone (top 8 %, bottom 20 %).
- <= 7 words, one idea, appears within the first 0.3 s of the shot it explains, leaves before the next idea.
- Counters are live (`eif` expression): use real data (telemetry altitude/speed at the shot times), never invented.
