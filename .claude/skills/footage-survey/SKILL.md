---
name: footage-survey
description: Understand a folder of Insta360 footage before deciding anything. Use first, whenever the user names a footage folder.
---
# Footage survey

Goal: know what is in the folder well enough to pitch concepts, and know which takes are worthless.

1. `python -m studio clips <folder>`: takes, lengths, `.insv` (full) vs `.lrv` (proxy), logs (`.igc`).
   A take = one continuous recording (the camera splits >30 min into files that are joined).
2. **Many short takes (holiday):** `studio pano <folder>`; read every sheet image. Each tile is the whole sphere
   (equirectangular) from the proxy, labelled `#index day-time length`. Write down places, people, light, motion,
   dead takes (black, hand over lens, pocket). Then `studio rows <folder> 10,12,76` to see how shortlisted takes
   develop over time (4 moments each).
3. **One long take (flight):** sensors first (`python -m core.cli analyze <folder> --out work/<name>`): phases,
   altitude, speed, vario; then `studio sheet <folder> --at t1,t2,... --views ...` around the interesting
   phases, and sparsely over the rest to find what only a camera could catch (sun, clouds, other aircraft).
   Mid-flight hours are usually repetitive: say so and reject them.
4. **Audio:** loudness per second (soundfile RMS) and speech: `faster-whisper` (`base`, language auto) on the
   spans you might use. Pass a numpy array (`soundfile.read(..., dtype="float32")`) because the bundled `av` rejects
   file paths; set `PYTHONUTF8=1` on Windows. Treat the transcript as hints only (Polish `base` model is poor).
5. **Write the survey to `knowledge/collections/<name>.md`**: what is where (take index + times), best moments,
   rejected material and why, facts you are sure of vs guessed (place names!). Never invent place names: label only
   what is recognisable (landmarks, signs) and flag the rest for the user.
6. Privacy: crowds and strangers' faces appear in public places; avoid framing a stranger as the subject, and
   mention it in the delivery notes.

Views reference: in a mount's frame yaw 0 = the lens facing away from the holder (selfie stick) or the nose
(glider panel mount); yaw 180 = the holder / the pilot; pitch + up. Contact sheets come from the LRV proxy, whose
rough stitch shows seams that the final SDK stitch does not have: do not judge seams from sheets.
