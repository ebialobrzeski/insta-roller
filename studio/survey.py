"""Look at footage: labelled contact sheets of several camera directions at chosen moments.

The agent reads these sheets as images (it is the one deciding what is worth filming).
Sheets come from the LRV proxy, so they are cheap; nothing here touches the originals.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core import ffmpeg
from core.config import load_mount
from core.ingest import EQ, Recording

DEFAULT_VIEWS = [("front", 0, 0, 100), ("right", 90, 0, 100), ("back", 180, 0, 100), ("left", -90, 0, 100), ("up", 0, 70, 100)]
_FONT = None


def font(size: int = 18):
    global _FONT
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def parse_views(text: str | None) -> list[tuple[str, float, float, float]]:
    """'front:0:0:100,back:180:0:100' (name:yaw:pitch:fov) or None for the default five."""
    if not text:
        return DEFAULT_VIEWS
    out = []
    for item in text.split(","):
        n, y, p, f = item.split(":")
        out.append((n, float(y), float(p), float(f)))
    return out


def hms(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def strip(rec: Recording, mount_name: str, t: float, views, size: int, work: Path) -> Image.Image:
    """One row: every view of the moment t, side by side."""
    mount = load_mount(mount_name)
    src = rec.source_graph(mount, None, width=1664)
    n = len(views)
    split = f"{EQ}split={n}" + "".join(f"[s{i}]" for i in range(n))
    panes = ";".join(f"[s{i}]v360=input=e:output=flat:w={size}:h={size * 9 // 16}:d_fov={fov:g}:yaw={yaw:g}:pitch={pitch:g}:interp=cubic[p{i}]"
                     for i, (_, yaw, pitch, fov) in enumerate(views))
    graph = f"{src};{split};{panes};" + "".join(f"[p{i}]" for i in range(n)) + f"hstack=inputs={n}[o]"
    tmp = work / "strip.png"
    work.mkdir(parents=True, exist_ok=True)
    ffmpeg.run([*rec.input_args(work, t, 0.1, still=False), "-filter_complex", graph, "-map", "[o]", "-frames:v", "1", str(tmp)])
    return Image.open(tmp).convert("RGB")


def sheet(rec: Recording, mount_name: str, times: list[float], views, size: int, work: Path, out: Path, title: str = "") -> Path:
    rows = [strip(rec, mount_name, t, views, size, work) for t in times]
    w, h = rows[0].size
    head = 26
    img = Image.new("RGB", (w + 80, len(rows) * (h + head) + 30), (16, 16, 16))
    d = ImageDraw.Draw(img)
    d.text((6, 4), title or rec.id, fill=(255, 255, 255), font=font(16))
    for i, (t, row) in enumerate(zip(times, rows)):
        y = 30 + i * (h + head)
        d.text((6, y + 4), f"{hms(t)}  ({t:.0f}s)", fill=(255, 220, 90), font=font(16))
        for j, (name, yaw, pitch, _) in enumerate(views):
            d.text((80 + j * (w // len(views)) + 6, y + 4), f"{name} yaw{yaw:g} p{pitch:g}", fill=(150, 220, 255), font=font(13))
        img.paste(row, (80, y + head))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=88)
    return out


def pano(rec: Recording, mount_name: str, t: float, width: int, work: Path) -> Image.Image:
    """The whole sphere as one 2:1 picture (equirectangular) at moment t, from the proxy."""
    mount = load_mount(mount_name)
    tmp = work / "pano.png"
    work.mkdir(parents=True, exist_ok=True)
    graph = f"{rec.source_graph(mount, None, width=width * 2)};{EQ}scale={width}:{width // 2}[o]"
    ffmpeg.run([*rec.input_args(work, t, 0.1), "-filter_complex", graph, "-map", "[o]", "-frames:v", "1", str(tmp)])
    return Image.open(tmp).convert("RGB")


def pano_sheets(recs: list[tuple[int, Recording]], mount_name: str, out_dir: Path, work: Path, at: float = 0.5,
                cols: int = 3, rows: int = 8, width: int = 480) -> list[Path]:
    """Contact sheets of whole-sphere stills, one per take, labelled with index, id, length. For choosing what to look at."""
    out_dir.mkdir(parents=True, exist_ok=True)
    per = cols * rows
    paths = []
    for s in range(0, len(recs), per):
        chunk = recs[s:s + per]
        h = width // 2
        img = Image.new("RGB", (cols * width, ((len(chunk) + cols - 1) // cols) * (h + 0)), (16, 16, 16))
        d = ImageDraw.Draw(img)
        for k, (i, rec) in enumerate(chunk):
            try:
                tile = pano(rec, mount_name, max(min(rec.duration_s * at, rec.duration_s - 0.3), 0), width, work)
            except RuntimeError:
                continue
            x, y = (k % cols) * width, (k // cols) * h
            img.paste(tile, (x, y))
            d.rectangle((x, y, x + 330, y + 20), fill=(0, 0, 0))
            d.text((x + 4, y + 2), f"#{i} {rec.id[4:13]} {rec.duration_s:.0f}s", fill=(255, 230, 90), font=font(15))
        p = out_dir / f"pano_{s // per + 1:02d}.jpg"
        img.save(p, quality=85)
        paths.append(p)
    return paths


def pano_rows(recs: list[tuple[int, Recording]], mount_name: str, fractions: list[float], out: Path, work: Path, width: int = 360) -> Path:
    """One row per take, one whole-sphere still per moment (fractions of its length): how a take develops."""
    h = width // 2
    img = Image.new("RGB", (len(fractions) * width, len(recs) * h), (16, 16, 16))
    d = ImageDraw.Draw(img)
    for r, (i, rec) in enumerate(recs):
        for c, f in enumerate(fractions):
            t = max(min(rec.duration_s * f, rec.duration_s - 0.3), 0)
            try:
                img.paste(pano(rec, mount_name, t, width, work), (c * width, r * h))
            except RuntimeError:
                continue
            d.rectangle((c * width, r * h, c * width + 200, r * h + 18), fill=(0, 0, 0))
            d.text((c * width + 3, r * h + 1), f"#{i} {t:.0f}/{rec.duration_s:.0f}s", fill=(255, 230, 90), font=font(14))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=85)
    return out
