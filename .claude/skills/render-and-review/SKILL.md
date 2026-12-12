---
name: render-and-review
description: Render an edit list, run the review, summarise the numbers and name the sheets to read. Use after writing or changing work/edl/<piece>.json.
disable-model-invocation: true
---
Argument: the EDL path, e.g. `work/edl/cruise_v3.json`.

1. `.venv\Scripts\python.exe -m studio render <edl>`; the last line is the mp4 (long GPU job: run it in the
   background; cached stitches make a re-render fast, new spans stitch at roughly 5 s per second of footage).
2. `.venv\Scripts\python.exe -m studio review <mp4> --every 1.0 --cols 8 --width 220 --out work/review/<name>`.
3. Report the numbers: duration, size, LUFS (target about -14), true peak (<= -1.5 wanted), cuts, black, frozen.
   Say that sound was measured and not heard.
4. Read every `work/review/<name>/sheet_*.jpg` as an image, then judge with `review-and-iterate`
   (hook, obstructions, information per shot, rhythm, text, ending, faces / banners of third parties).
5. At most three fix passes per piece; then list what is still weak. Packaging goes to `work/pieces/<piece>.md`.
