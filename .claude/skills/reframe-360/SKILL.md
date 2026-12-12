---
name: reframe-360
description: How to write the edit list (EDL) and move a virtual camera inside stitched 360 video: views, moves, horizon, world-held views, projections, speed. Read before writing any EDL.
---
# Reframing 360 footage

The EDL (see `studio/edl.py` docstring; examples in `work/edl/` after a session, `knowledge/edl-examples/`) is one JSON
per piece. A shot = a span of a take + a list of *views*; the camera visits the views in order with a smooth move.

## View fields (core.config.Preset)
`yaw pitch fov` (diagonal field of view), `fov_end` (slow zoom while held), `pan_dps` (slow turn), `roll_turns`,
`horizon` (`aircraft` = picture banks with the aircraft, `locked` = level), `world: true` (keep a compass direction:
the landscape stands still while the aircraft turns; needs IGC telemetry), `target: "home"`, `projection`
(`flat`, `planet` = stereographic ball, `fisheye`), `exposure_ev`, `safe_zone` (false = frame on the full picture).
Projection cannot change inside a shot. A planet *unroll*: one planet-projection shot, view 1 `pitch -90 fov 290`,
view 2 `pitch 0 fov 110`.

## Mount frames
- `glider_panel` (camera in the cockpit facing back at the pilot, tilted -40 degrees; the mount rotates it level):
  yaw 0 = nose, 90 right wing, 180 = pilot. Best finds: right/left wing views `yaw +-100 pitch -15..-5` (ground falling
  away), `front pitch 25-35` for sky/clouds, pilot `yaw 180 pitch 5-8 fov 82-90`. The instrument monitor sits near yaw
  100-115, low: keep pitch >= 0 or yaw >= 115 to avoid a black block in the corner.
- `selfie_stick` (SDK direction-lock, stabilised): yaw 0 = away from the holder, 180 = holder. Level horizon.
Check yaw/pitch with `studio sheet` first, then with a real render; never trust a guess.

## Craft
- 1-2 views per shot is plenty; every extra move must have a reason. Big yaw swings >90 degrees in <2 s read as
  whip-pans (use on purpose, with a cut that hides them).
- A fov 100-110 frame fills a phone well; <85 feels telephoto and magnifies stitch error; >120 shows stretched edges.
- Push-in (`fov` 105 -> 90) on a held subject is the safe move; pan along something that is itself moving.
- Aircraft banked horizons look dramatic in climbs and boring in cruise; `locked` makes cruise calm.
- Speed: `speed` != 1 drops the natural sound for that shot. Ramps are separate shots (e.g. 1.0 then 2.0).
- Frame timing: video is 29.97 fps source, 30 fps output; times are seconds on the take's timeline.

## Quality settings that matter
Stitch at the lenses' native resolution (`stitch_width: 0` in the EDL), `ai` stitch, 120 Mbit intermediate;
reframing uses cubic interpolation; shots encode at constant quality 16 (NVENC). Do not downscale before reframing.
