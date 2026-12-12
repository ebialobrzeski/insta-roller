"""Edit list -> rendered shots. The EDL is a JSON file the agent writes by hand, one per video.

{
  "title": "...", "out": "work/pieces/x.mp4", "folder": "<footage folder>", "mount": "glider_panel",
  "profile": "flight", "telemetry": "work/flight/telemetry.json",      # telemetry only for flights
  "size": [1080, 1920], "fps": 30, "transition_s": 1.2,
  "shots": [
    {"id": "launch", "t0": 846.0, "dur": 6.0, "speed": 1.0,           # seconds on the take's timeline (see `studio clips`)
     "rec": "<take id, optional>",
     "views": [ {"yaw": 0, "pitch": 20, "fov": 100, "fov_end": 80, "horizon": "locked", "world": false,
                 "pan_dps": 0, "roll_turns": 0, "projection": "flat", "exposure_ev": 0}, ... ],   # a camera move between views
     "second": [ ...views of a lower picture (split frame)... ] }
  ]
}

Every field of a view is a core.config.Preset field. Views in one shot are visited in order with
a smooth camera move between them; the first view is where the shot begins.
"""
from __future__ import annotations

import json
from pathlib import Path

from core import contracts, render, stitch
from core.config import load_mount, load_profile
from core.contracts import FramingPlan, ReelPlan, Shot, Telemetry
from core.framing import plan_framing
from core.ingest import discover


def load(path: Path) -> dict:
    edl = json.loads(Path(path).read_text(encoding="utf-8"))
    for k in ("folder", "mount", "shots"):
        if k not in edl:
            raise SystemExit(f"EDL needs '{k}'")
    return edl


def build(edl: dict, work: Path, source: str = "sdk", stitch_type: str = "ai") -> tuple[FramingPlan, render.Context]:
    profile = load_profile(edl.get("profile", "flight"))
    profile.audio = False                       # sound is made in the finishing step, not per shot
    profile.overlay.enabled = False             # captions and data are drawn by the finishing step
    profile.export.quality = edl.get("quality", 17)
    profile.output.width, profile.output.height = edl.get("size", [1080, 1920])      # vertical unless told otherwise
    profile.output.fps = edl.get("fps", profile.output.fps)
    profile.transition_s = edl.get("transition_s", profile.transition_s)
    profile.max_turn_dps = edl.get("max_turn_dps", 0)
    mount = load_mount(edl["mount"])
    recs, _ = discover(Path(edl["folder"]))
    by_id = {r.id: r for r in recs}
    if "sdk" in mount.calibration and "stitch_width" in edl:      # 0 = the lenses' own resolution
        mount.calibration["sdk"] = mount.calibration["sdk"].model_copy(update={"width": edl["stitch_width"] or None})
    main = by_id[edl["rec"]] if edl.get("rec") else max(recs, key=lambda r: r.duration_s)
    tele = None
    if edl.get("telemetry"):
        tele = contracts.read(Path(edl["telemetry"]), Telemetry)

    shots, names = [], 0
    for i, s in enumerate(edl["shots"]):
        views = {}
        for key in ("views", "second"):
            for j, v in enumerate(s.get(key, [])):
                views[f"{key[0]}{i}_{j}"] = v
        framing = [f"v{i}_{j}" for j in range(len(s["views"]))]
        second = [f"s{i}_{j}" for j in range(len(s.get("second", [])))]
        views = {**{f"v{i}_{j}": v for j, v in enumerate(s["views"])}, **{f"s{i}_{j}": v for j, v in enumerate(s.get("second", []))}}
        rid = s.get("rec", "")
        if isinstance(rid, int):                  # the index `studio clips` / `pano` print
            rid = recs[rid].id
        shots.append(Shot(index=i, scene_id=s.get("id", f"shot{i}"), type="edl", start_s=s["t0"], duration_s=s["dur"],
                          framing=framing, recording=rid, speed=s.get("speed", 1.0),
                          attrs={"views": views}, second=second))
    reel = ReelPlan(theme=edl.get("title", "edl")[:40], target_length_s=0, length_s=sum(s.duration_s / s.speed for s in shots), shots=shots, edited=True)
    cal = main.calibration(mount)
    sdk_cal = mount.calibration.get("sdk")
    plan = plan_framing(reel, profile, mount, tele, sdk_cal)
    exe = stitch.find_exe()
    stitcher = None
    if source == "sdk":
        if exe is None:
            raise SystemExit("Media SDK stitcher not built: python tools/sdk.py build")
        stitcher = stitch.Stitcher(exe, work / "stitched", 200, stitch_type=stitch_type)
    recordings = {r.id: r for r in recs}
    recordings[""] = main
    ctx = render.Context(recordings, mount, profile, work, work / "ffmpeg.log", tele, None, stitcher, source)
    return plan, ctx


def render_parts(plan: FramingPlan, ctx: render.Context, progress=print) -> list[Path]:
    """Every shot rendered (two at once, cached), in order."""
    from concurrent.futures import ThreadPoolExecutor
    render._stitch_ahead(plan, ctx)
    with ThreadPoolExecutor(max_workers=render.SHOTS_AT_ONCE) as pool:
        return list(pool.map(lambda sh: render.render_shot(sh, plan, ctx), plan.shots))
