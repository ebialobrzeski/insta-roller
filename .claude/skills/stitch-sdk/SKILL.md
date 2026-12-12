---
name: stitch-sdk
description: Insta360 Media SDK stitching: setup from the pinned archives, options, what was audited, known limits. Use when stitching fails, looks wrong, or when changing quality settings.
---
# Media SDK stitching

- SDK 3.2.0 (Camera SDK 2.2.4 bundle) lives in the two zip archives in the repo root. Insta360's agreement forbids
  redistributing it, no archive has a licence file, so **nothing of it is committed**: `python tools/sdk.py` unpacks it
  into `sdk/` (git-ignored) verifying SHA-256 against `sdk.lock.json`, then builds `stitcher/` (CMake, VS 2022 Build
  Tools) into `stitcher/build/Release/insta-stitcher.exe`. Linux: same script, archive `Linux_...zip`.
- `core/stitch.py` wraps it: spans are cut from the `.insv` without re-encoding, the camera trailer (`inst` box with
  lens calibration + gyro) is re-attached, and the SDK stitches the short file; results are cached under
  `work/<...>/stitched` keyed by file, span, stabilisation and **quality options** (so a quality change re-stitches).
- Quality defaults (2026-12 audit, `docs/stitch-audit.md`): `--stitch-type ai`, `--bitrate 120M`, native resolution,
  hardware NVENC (H.264 up to 4096 px wide, H.265 above). Not the encoder default (it gave ~56 Mbit for 5.7K).
- Stabilisation per mount: `none` (glider: the picture must bank with the aircraft), `direction-lock` (selfie stick:
  FlowState + level horizon + fixed heading), `flowstate`. FlowState needs the gyro from the file start, so a
  stabilised span is cut from 0 to its end (clips <= 60 s are stitched whole and shared).
- One process = one GPU. The RTX 4080 SUPER stitches 5.7K at about real time and 8K at 0.5-1x.
- The SDK logs harmless "Deinit but optStitchResList_ not null" errors on exit; only the exit code matters.
- Silent fallbacks are forbidden: no stitcher -> `render` aborts. `--source proxy|ffmpeg` exist for surveys.
- Studio comparison: Insta360 Studio is installed on the owner's PC (no CLI). A like-for-like check needs a Studio
  export of the same span; ask the user to export one (or use computer-use with their approval) and compare with
  `ffmpeg -lavfi psnr/ssim` and crops at the seams (yaw +-90 degrees of the lens layout, x = 25 % and 75 %).
