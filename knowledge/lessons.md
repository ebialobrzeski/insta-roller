# Lessons (append; technique, number, evidence)

## Stitching
- SDK 3.2.0 stitches 5.7K at roughly real time on the RTX 4080 SUPER (6 s span ≈ 5 s). 8K cruise spans: ~3.5 min for 10 shots cold, 46 s warm (cache in `work/stitched`).
- Stitch types differ for real: PSNR vs optflow-default on a 6 s flight span (no stabilisation): optflow 100M 44.0, optflow+fusion 41.6, ai 31.2, dynamic 32.2 (work/ab/run_ab.py). Default is `ai` at 120M; default SDK bitrate gave ~56 Mbit, too low to keep detail after the reframe re-encode.
- The LRV proxy has seams that the SDK output does not: judge seams only on SDK stitches, never on `studio sheet` / `pano` stills.
- No Insta360 Studio comparison has been made (no CLI; needs the user's own export).

## Reframing and framing
- The mounts' named views are only a starting point; every shot's yaw/pitch is chosen by looking at `rows`/`sheet` first. Equirect x position maps to yaw = (x/width - 0.5)*360.
- Glider panel: the black instrument monitor intrudes at the lower right of right-wing views when pitch < 0 and yaw < 115. Use pitch >= 0 or yaw >= 115 there. The pink streamer on the left wing is constant.
- A static 8 s shot of mostly empty sky is dead; shots with no motion need <= 5 s or a camera move.
- Selfie stick: the holder is always in the sphere; views at yaw ~±130..180 show them. Strangers in crowds fill the lower half of many holiday shots: prefer pitch >= 5 or tilt up.

## Tools (gotchas)
- drawtext: write the text to a `textfile` (no escaping of `:` `,`); quote `y='...'` expressions; a live counter uses `%{eif:expr:d}` inside that file.
- Filter inputs count two args each in the ffmpeg command: keep an explicit input counter.
- Output size must default to 1080x1920 for social; the holiday profile defaults to landscape.
- faster-whisper with av 19: pass a float32 numpy array, not a path; set `PYTHONUTF8=1` on Windows. `base` model transcribes Polish speech poorly: use for "is there speech", not for subtitles.
- The `rec` field in an EDL and the `#` in `pano` / `rows` are the same index (`studio clips`).

## Craft
- Counters (km/h 3->87, altitude 316->428 m) driven by real telemetry are the strongest hook on the flight piece. Captions need to be 150px+ for numbers, 72px+ for sentences on 1080x1920.
- Montages of 10 landmarks at 3 s read as a slideshow; fewer, longer, varied shots with a hook win.

## From the critic pass (cruise / flight / Alghero, Dec 2026)
- On Windows `write_text` turns `\n` into CRLF and drawtext draws a blank line between caption lines: write caption files with `newline="\n"` (fixed in studio/finish.py, tested).
- The "monitor" in glider right-wing views is the camera's own suction mount plus the instrument monitor. Clean wing views: yaw 76-90, pitch >= +6, fov ~92. At pitch < -10 the suction cup fills the bottom.
- Hook questions need an answer in the piece: the flight hook ("how does a glider start without an engine?") only worked once "Wyciagarka" was named. Altitude numbers need their datum ("n.p.m.").
- Static holds: 8 s of one view with only a number changing is dead (cut city 8 -> 5.5 s); a 4 s pilot face with no caption cut to 2 s.
- Third-party banners and strangers' faces (kids, tourists) are what a critic flags first; tilt up / pitch >= 30 removes both on holiday decks and in museums.
- Put place labels only where something in frame proves them (banner, landmark), and keep captions out of the lower ~25 % (Reels UI).
- Critic verdict "reject, recut" on the first cruise montage came from opening on crowds and burying the sea at 10 s: open on the strongest, cleanest image.

## Technique log (technique | footage nature | result | evidence) -- append after every piece
- world-held view (`world: true`) | glider panel, thermal | not yet used on a final | planned for flight 2, see `work/plans/`
- planet unroll | any | not yet used on a final | EDL syntax in `reframe-360`; test on a static scenic take first
- virtual multi-camera | static camera at the centre of a group (seniors' class) | not yet rendered | see `knowledge/collections/zajecia-seniorzy-2026-12-10.md`
