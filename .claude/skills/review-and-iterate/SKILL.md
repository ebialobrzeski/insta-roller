---
name: review-and-iterate
description: How to watch a rendered video with the tools you have, judge it like a harsh editor, and fix it. Use after every render.
---
# Review and iterate

1. `python -m studio review work/pieces/<x>.mp4 --every 1.5 --cols 10 --width 180` -> `work/review/<x>/sheet_NN.jpg`
   (time-stamped frames) + `report.json` (LUFS, true peak, scene cuts, black, frozen). Read **all** sheets.
2. Judge, in this order, writing each as a finding with timecode:
   - **Hook**: is frame 0-1.5 s the strongest thing? text legible, subject in the safe zone?
   - **Obstructions & artefacts**: mounts, hands, lens flare ghosts, seams (look at the sphere edge yaw +-90),
     warped faces, stitched limbs, jitter, horizon tilt that is not intended.
   - **Third parties**: recognisable strangers' faces (children above all), operator banners and logos, number
     plates; tilt up, reframe or cut; say what is left for the owner to decide.
   - **Information per shot**: a shot that adds nothing new for >2 s is a cut candidate.
   - **Rhythm**: all shots the same length = template smell.
   - **Text**: size, contrast, overlaps with UI zones, spelling (Polish diacritics render?).
   - **Sound**: LUFS ~ -14, true peak <= -1.5, no section >10 dB off. State that you did not listen.
   - **Ending**: payoff then air; clean loop.
3. For publishable pieces spawn the `critic` agent with the file, EDL and your concept; it must roast, with
   ranked problems and evidence.
4. Fix in the EDL (not by patching the video), re-render (cached stitches make this fast), review again.
   Cap: three passes; then report what remains.
5. Preserve what worked: append to `knowledge/lessons.md` (what, why, numbers). Failed experiments are as valuable.
6. Ask the final question: *would the owner publish this unedited?* If not, it is not done.
