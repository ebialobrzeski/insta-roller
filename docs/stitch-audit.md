# Stitch audit

What was checked, what was found, what is still open. Numbers come from this PC (RTX 4080 SUPER,
Media SDK 3.2.0 built from the pinned archives, `tools/sdk.py`).

## Pipeline

`.insv` span -> `ffmpeg -c copy` cut + re-attached `inst` trailer (calibration, gyro) -> SDK stitcher
(`stitcher/src/main.cpp`) -> equirect mp4 in `work/stitched/<fingerprint>` -> v360 reframe with
`sendcmd` keyframes (cubic) -> NVENC finish. The fingerprint includes stitch type and bitrate, so a
quality change never reuses an old stitch. `render` refuses proxy / FFmpeg stitches for finals.

## Findings

| Question | Result |
| --- | --- |
| Speed | 5.7K span stitches about real time (6 s span in ~5 s); 8K cruise spans ~3.5 min for 10 shots cold |
| Stitch type | optflow, optflow+fusion, ai and dynamic differ measurably: PSNR against optflow default is 44.0 / 41.6 / 31.2 / 32.2 dB (6 s flight span). `ai` is the default |
| Bitrate | SDK default gave ~56 Mbit; 100-120M doubles the file size (42 -> 80 MB for 6 s) and keeps detail through the reframe re-encode. Default 120M |
| Silent fallbacks | removed: SDK missing -> hard stop; provenance json written next to every render |
| Stabilisation | `none | flowstate | direction-lock` exposed in the wrapper; flights use the heading/horizon logic of `core/framing.py` instead of FlowState because the camera is fixed to the glider |

## Open

- No Insta360 Studio side-by-side: Studio has no CLI. Needs the user to export the same span from Studio, then compare crops at yaw +-90 (the seam) and frame-to-frame jitter.
- A real seam inspection of close subjects (cruise, selfie stick) was not finished: the proxy stills show seams that the SDK output does not, so only SDK stitches count (see `knowledge/lessons.md`).
- FlowState and direction-lock were not evaluated on moving-camera footage (the selfie-stick takes are the candidates).
