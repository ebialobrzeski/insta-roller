# insta-roller

An AI-assisted repository that turns raw Insta360 X5 footage into social-media videos.
There is no app to launch: you open this repo in Claude Code (or another coding agent), name a
footage folder and say *"make something great"*. The agent watches the footage, decides what story it
holds, writes an edit list, renders, watches the result and iterates.
`CLAUDE.md` is the agent's manual; this file is for you.

## What is here

| Path | What |
| --- | --- |
| `CLAUDE.md` | the creative director's loop and hard rules |
| `.claude/skills/` | the craft: footage survey, creative direction, 360 reframing, SDK stitching, sound and captions, review loop, trend research |
| `.claude/agents/` | `critic` (harsh reviewer), `footage-scout`, `trend-researcher`, `shoot-planner` (script + shot list for new recordings) |
| `studio/` | the agent's editing bay: `clips`, `pano`, `rows`, `sheet`, `render <edl.json>`, `review <video>` |
| `core/` | engine: ingest, Media SDK stitch cache, v360 reframing, flight telemetry (IGC + gyro), mounts |
| `profiles/mounts/` | camera mounts (glider panel, selfie stick, motor-glider canopy) |
| `knowledge/` | memory across sessions: lessons, trends, per-collection notes, example EDLs |
| `stitcher/`, `tools/sdk.py` | C++ wrapper of the Insta360 Media SDK and its bootstrap |
| `docs/legacy-pipeline.md` | the older fully automatic pipeline (`insta-roller run ...`), kept as an optional rough-cut engine |

## Setup

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,studio]"
.\.venv\Scripts\python.exe tools\sdk.py bootstrap   # verifies and unpacks the SDK from the zips in the repo root
.\.venv\Scripts\python.exe tools\sdk.py build       # builds the stitcher (Visual Studio is found automatically)
```

The Insta360 SDK archives stay in the repo root and are git-ignored: the licence forbids
redistributing them. Hashes are pinned in `sdk.lock.json`.

## Use

Open the repo in the agent and say, for example:

> Footage is in `D:\Footage\Trip`. Make the best social videos you can from it.

Footage is read-only; everything else goes to `work/` (git-ignored): stitch caches, edit lists
(`work/edl/`), videos and packaging notes (`work/pieces/`), review sheets (`work/review/`).
Put licensed music in `music/` (git-ignored); without it the pieces carry natural sound only.

By hand: `python -m studio render work/edl/<piece>.json`, then `python -m studio review work/pieces/<piece>.mp4`.
Examples of working edit lists: `knowledge/edl-examples/`.

## Limits

The agent cannot listen: sound is measured (LUFS, peak), not heard. Place names are only used when
something in the footage proves them. Faces of strangers in crowds are a privacy judgement call that
is flagged in each piece's notes.
