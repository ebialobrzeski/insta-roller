---
name: footage-uses
description: Every way Insta360 footage can be used, chosen by the nature of the footage (static centre camera, walking stick, vehicle or aircraft mount, water, group event, long take). Read after the survey and before concepts; log what worked.
---
# Using 360 footage: from nature to technique

A 360 clip is not one video, it is every camera angle at once, decided after the fact. The question is never
"which template", but "what does THIS footage let me do that a normal camera could not".
Web tips below are hypotheses (vendor forums and creator posts, see `knowledge/sources.md`); our own results go
to `knowledge/lessons.md` under "Technique log" so the catalogue gets truer with every piece.

## 1. Classify the footage (write it in the collection note, one line each)
- **Camera motion**: static (tripod / table / centre of a group) | walking or held on a stick | mounted on a vehicle
  or aircraft | spinning or thrown | drone.
- **Subject**: group of people | one person (the holder) | place or landmark | nature or water | machine and instruments.
- **Duration**: one long take (an hour) | many short takes | a loop or time-lapse.
- **Sound**: speech that matters | ambient | loud engine or wind | silence.
- **Data**: IGC / GPS / gyro available? Pipeline expects dual-fisheye `.insv` (`studio clips` shows `kind`);
  single-lens or in-camera-processed clips are flat video: treat them as ordinary footage, not 360.

## 2. Nature -> the uses that fit (pick several, they become concepts)
| Nature | Uses that exploit it | Watch out |
| --- | --- | --- |
| **Static, centre of a group** (class, party, meeting, table) | **Virtual multi-camera**: one sensor becomes 5 cameras: cut between people, hold a reaction, reveal what happens behind the speaker; audio-led picking of moments (laughter, peaks); "one moment, five angles" carousel; slow world-held look round the circle; time-lapse of a long session | Do not cut every 2 s: the strength is simultaneity. Consent and faces. Long takes hide the good 40 s: find them by audio level and motion, not by scrubbing |
| **Walking with the invisible stick** | Fake-drone pull-away (stick high, walk away, fov wide); reveal turn (face to place); "see what I see / see my face" back-and-forth; planet unroll at the start or end; one continuous walk instead of cut landmarks | Stick shadows; fast motion defeats stick removal; crowds fill the lower half: tilt up |
| **Vehicle / aircraft / bike** | Data story (live speed and altitude counters); world-held view (landscape still while the vehicle turns); looking back at the driver or pilot; split frame: ahead and behind at once; hyperlapse of a long leg | Mount hardware in frame (suction cup, monitor): keep pitch up and yaw away; dead cruise: cut or speed up |
| **Static scenic (boat deck, viewpoint, tripod)** | Slow pan or tilt reveal; planet unroll; time-lapse (sunrise, clouds, port arrival); "then and now" at two times of day from one spot; ambient sound as the story | Static shot needs motion in the world; <= 5 s unless something moves |
| **Water, sport, action** | Follow a subject with a pan; hold a view while the camera moves (jump / wave); slow motion ONLY if recorded at high fps; bullet-time orbit if recorded for it | Spray on lens; fast pans need the SDK stitch at full resolution |
| **Interior / architecture** | Tilt up reveal (ceiling), slow push along a corridor, look-around from the centre | Strangers' faces: tilt up or choose empty moments |
| **Night / low light** | PureVideo recorded footage, lights as subject, long calm shots | Noise magnified by zoom: keep fov >= 100 |
| **Timelapse / TimeShift clips** | They are already the effect: add a reframe move and sound design, do not speed up again | Fixed fps and resolution per mode |

## 3. Technique catalogue (what each is, how to do it with OUR tools)
Status: **EDL** = available in `work/edl/*.json` now (see `reframe-360`); **gap** = not built, do not promise it.
- **Reveal turn / look-around**: two views with a yaw difference, or `pan_dps`. EDL.
- **Push-in / pull-out**: `fov` -> `fov_end` on one view. EDL.
- **Tilt reveal (up or down)**: two views, same yaw, pitch changes. EDL. Dive effect: start pointing down, then raise.
- **Planet unroll / reverse planet**: planet projection, `pitch -90 fov ~290` then `pitch 0 fov ~110`; one projection per
  shot (a flat view cannot follow inside it). Insta360's own advice: ease in/out, 1-4 s. EDL for the unroll; ease is the
  default cubic. Tiny-planet and crystal-ball looks lose distortion correction in Insta360's tools: judge edges by eye.
- **Roll / spin transition**: `roll_turns` on a view, cut hidden at the spin. EDL. Best when shot low or at a feature
  that stays in centre.
- **Whip pan hidden by a cut**: yaw swing > 90 deg in < 2 s as the last frame of a shot and first of the next. EDL
  (two shots, matching direction).
- **World-held view / landmark hold**: `world: true`, `target: home` (needs IGC telemetry). EDL, flights only.
- **Split frame (two directions at once)**: `second` views. EDL.
- **Speed ramp / time-lapse of a take**: `speed` != 1 as separate shots (drops natural sound). EDL.
- **Fake drone (invisible stick)**: needs RECORDING: stick fully extended, walk backwards or away, camera high. Edit:
  fov 110-120, pitch -10..-30, optional slow `fov_end` pull. EDL (footage dependent).
- **Virtual multi-camera from a static take**: one shot per person or moment, 1.5-4 s each, cuts on action or
  speech turns; hold wide only to show the whole group. EDL. Pick moments by loudness peaks (ffmpeg `ebur128` per
  second; **gap**: `studio review` only reports whole-file loudness) and motion, then confirm in `rows`.
- **One moment, five angles (carousel or sequence)**: grab five reframes of the same instant. Stills = `studio sheet`/
  `pano` style v360 frames; **gap**: no `studio still` command that writes full-resolution stills yet.
- **Bullet time / jump planet / time flip / TimeShift templates**: Insta360 app features (Shot Lab); recorded with
  special modes. Not reproducible from ordinary footage by us: do not claim them. Tell the user if their footage would
  suit the app's template, instead of faking it.
- **Subject tracking (Deep Track)**: **gap** in the studio path (`track:` presets belong to the legacy pipeline and
  need face data); approximate with keyframed `pan_dps` and say so.
- **Clone / ghost tricks, stick-vanish edits, beat-synced cuts**: **gap** (beat grid with `librosa` is possible, not built).
- **Cover frames, 360 photos, panoramas**: extract a stitched frame and reframe to 4:5 or 9:16; a flat equirect still can
  also serve as a 360 photo post. Partial (`studio pano`), full-res export is a **gap**.

## 4. Recording-time facts worth knowing (they decide which uses exist)
- Modes the X5 manual lists: Timelapse (static), TimeShift (hyperlapse while moving), Bullet Time (slow motion
  while swinging the camera; sources disagree on the exact frame rate), Loop Recording and Road Mode, PureVideo
  (low light), single-lens modes (Me Mode, FreeFrame), Active HDR in 360 video (lower fps cap). Check the real
  resolution and fps of the take with `studio clips` before promising slow motion or zoom.
- Higher resolution = more room to zoom in later; the camera far from the body gives stronger "drone" and scale feeling.
- Reframing everything by keyframes is slow: budget passes, reuse EDL snippets from `knowledge/edl-examples/`.

## 5. How to use this skill (the loop)
1. Survey, then classify (section 1) and add the line to `knowledge/collections/<name>.md`.
2. For each concept in `creative-direction`, name at least one technique from section 2-3 that only this footage's
   nature allows. A montage with none is a weak concept.
3. Mark every technique you plan as EDL or gap; for a gap either build a small step (and a test) or drop it, say which.
4. After the render and review, append to `knowledge/lessons.md` "Technique log": technique | footage nature | result
   (worked / failed / partly) | number or evidence. If a web tip failed, say so: the catalogue is ours, not theirs.
5. New tips found online go to `knowledge/sources.md` with date and trust level; never copy text, restate in your own words.
