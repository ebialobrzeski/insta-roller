"""python -m studio <command>  (see CLAUDE.md for the workflow)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.ingest import discover

from . import edl as edl_mod
from . import finish, review
from . import survey


def _rec(folder: Path, which: str):
    recs, _ = discover(folder)
    if which.isdigit():
        return recs[int(which)]
    for r in recs:
        if r.id == which:
            return r
    sys.exit("recording not found; ids: " + ", ".join(r.id for r in recs[:20]))


def cmd_clips(a):
    recs, igc = discover(Path(a.folder))
    rows = [{"i": i, "id": r.id, "kind": r.kind, "duration_s": round(r.duration_s, 1), "start_utc": r.start_utc,
             "size": r.size, "files": len(r.files), "variants": sorted(r.alt)} for i, r in enumerate(recs)]
    print(json.dumps({"recordings": rows, "igc": [str(p) for p in igc]}, indent=1))


def cmd_sheet(a):
    rec = _rec(Path(a.folder), a.rec)
    if a.at:
        times = [float(x) for x in a.at.split(",")]
    else:
        n = a.count
        times = [rec.duration_s * (i + 0.5) / n for i in range(n)]
    times = [min(t, rec.duration_s - 0.2) for t in times]
    out = survey.sheet(rec, a.mount, times, survey.parse_views(a.views), a.size, Path(a.work), Path(a.out), title=f"{rec.id} ({survey.hms(rec.duration_s)})")
    print(out)


def cmd_pano(a):
    recs, _ = discover(Path(a.folder))
    chosen = [(i, r) for i, r in enumerate(recs) if (not a.day or r.id.startswith(a.day)) and r.duration_s > 1.0]
    for p in survey.pano_sheets(chosen, a.mount, Path(a.out), Path(a.work), a.at, a.cols, a.rows, a.width):
        print(p)


def cmd_rows(a):
    recs, _ = discover(Path(a.folder))
    chosen = [(int(i), recs[int(i)]) for i in a.takes.split(",")]
    fr = [float(x) for x in a.at.split(",")]
    print(survey.pano_rows(chosen, a.mount, fr, Path(a.out), Path(a.work), a.width))


def cmd_render(a):
    from core import render
    e = edl_mod.load(Path(a.edl))
    work = Path(a.work).resolve()
    plan, ctx = edl_mod.build(e, work, a.source)
    out = Path(e.get("out", "work/pieces/out.mp4")).resolve()
    if a.source != "sdk":                      # proxy / FFmpeg stitches are for surveys, never a final
        out = out.with_name(f"{out.stem}.DRAFT{out.suffix}")
    out.parent.mkdir(parents=True, exist_ok=True)
    parts = edl_mod.render_parts(plan, ctx)
    report = [{"shot": n, "scene": sh.scene_id, **(json.loads(side.read_text(encoding="utf-8")) if (side := p.with_suffix(".prov.json")).exists() else {"source": "unknown"})}
              for n, (sh, p) in enumerate(zip(plan.shots, parts), 1)]
    out.with_name(f"{out.stem}.provenance.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    finish.assemble(e, parts, plan, ctx, out, work / "ffmpeg.log")
    print(out)


def cmd_review(a):
    v = Path(a.video)
    out = Path(a.out or f"work/review/{v.stem}")
    files = review.sheets(v, out, a.every, a.cols, a.width)
    rep = review.report(v)
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))
    print("sheets:", *files, sep="\n  ")


def main(argv=None):
    p = argparse.ArgumentParser(prog="studio")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("clips", help="list the takes in a footage folder")
    c.add_argument("folder")
    c.set_defaults(fn=cmd_clips)
    s = sub.add_parser("sheet", help="contact sheet: several directions at several moments of one take")
    s.add_argument("folder")
    s.add_argument("--rec", default="0", help="take index or id (see `clips`)")
    s.add_argument("--at", help="comma separated seconds on the take's timeline")
    s.add_argument("--count", type=int, default=6, help="evenly spaced moments when --at is not given")
    s.add_argument("--views", help="name:yaw:pitch:fov,...")
    s.add_argument("--mount", default="glider_panel")
    s.add_argument("--size", type=int, default=420, help="width of one view in pixels")
    s.add_argument("--work", default="work/studio")
    s.add_argument("--out", default="work/studio/sheet.jpg")
    s.set_defaults(fn=cmd_sheet)
    q = sub.add_parser("pano", help="whole-sphere still of every take on contact sheets (what is in this folder?)")
    q.add_argument("folder")
    q.add_argument("--mount", default="selfie_stick")
    q.add_argument("--day", help="only takes whose id starts with this, e.g. 20250802")
    q.add_argument("--at", type=float, default=0.5, help="where in each take, 0..1")
    q.add_argument("--cols", type=int, default=3)
    q.add_argument("--rows", type=int, default=8)
    q.add_argument("--width", type=int, default=480)
    q.add_argument("--work", default="work/studio")
    q.add_argument("--out", default="work/survey/pano")
    q.set_defaults(fn=cmd_pano)
    w = sub.add_parser("rows", help="chosen takes, several moments each, whole-sphere stills: how a take develops")
    w.add_argument("folder")
    w.add_argument("takes", help="comma separated take indexes (from `clips` / `pano`)")
    w.add_argument("--at", default="0.1,0.35,0.6,0.85", help="fractions of each take")
    w.add_argument("--mount", default="selfie_stick")
    w.add_argument("--width", type=int, default=360)
    w.add_argument("--work", default="work/studio")
    w.add_argument("--out", default="work/survey/rows.jpg")
    w.set_defaults(fn=cmd_rows)
    r = sub.add_parser("render", help="render an edit list (JSON) to a video; see studio/edl.py")
    r.add_argument("edl")
    r.add_argument("--work", default="work/studio")
    r.add_argument("--source", default="sdk", choices=["sdk", "proxy", "ffmpeg"])
    r.set_defaults(fn=cmd_render)
    v = sub.add_parser("review", help="frame sheets + loudness/cuts/black/frozen report of a rendered video")
    v.add_argument("video")
    v.add_argument("--every", type=float, default=1.0, help="seconds between frames on the sheets")
    v.add_argument("--cols", type=int, default=8)
    v.add_argument("--width", type=int, default=200)
    v.add_argument("--out")
    v.set_defaults(fn=cmd_review)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
