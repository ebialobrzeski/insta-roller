"""Watch a render: frame sheets with time stamps, loudness, cuts, black or frozen frames.

The agent reads the sheets as images and the report as text, then decides what to fix.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from core import ffmpeg


def _run(args: list[str]) -> str:
    r = subprocess.run([ffmpeg.ffmpeg_exe(), "-hide_banner", "-nostdin", *args], capture_output=True, **ffmpeg.QUIET)
    return r.stderr.decode("utf-8", "replace")


def sheets(video: Path, out: Path, every_s: float = 1.0, cols: int = 8, width: int = 200, per_sheet: int = 32) -> list[Path]:
    """Frame sheets, one frame every `every_s`, a time stamp on each; several sheets when long."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("sheet_*.jpg"):
        old.unlink()
    font = "C\\:/Windows/Fonts/arialbd.ttf"
    vf = (f"fps=1/{every_s},scale={width}:-2,drawtext=fontfile='{font}':text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:fontcolor=yellow:"
          f"borderw=2:bordercolor=black,tile={cols}x{max(per_sheet // cols, 1)}")
    _run(["-i", str(video), "-vf", vf, "-q:v", "3", str(out / "sheet_%02d.jpg")])
    return sorted(out.glob("sheet_*.jpg"))


def report(video: Path) -> dict:
    info = _run(["-i", str(video)])
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    seconds = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]) if dur else 0.0
    size = re.search(r"Video: .*?, (\d+)x(\d+)", info)
    loud = _run(["-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = loud[loud.rfind("Summary:"):] if "Summary:" in loud else ""
    lufs = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
    cuts = re.findall(r"lavfi.scd.time=([\d.]+)", _run(["-i", str(video), "-vf", "scdet=t=12:s=1,metadata=print:file=-", "-an", "-f", "null", "-"]))
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", _run(["-i", str(video), "-vf", "blackdetect=d=0.1:pic_th=0.95", "-an", "-f", "null", "-"]))
    frozen = re.findall(r"freeze_start: ([\d.]+)", _run(["-i", str(video), "-vf", "freezedetect=n=-55dB:d=0.7", "-an", "-f", "null", "-"]))
    return {"seconds": round(seconds, 2), "size": [int(size[1]), int(size[2])] if size else None, "has_audio": "Audio:" in info,
            "lufs": float(lufs[1]) if lufs else None, "true_peak_db": float(peak[1]) if peak else None,
            "cuts_at_s": [round(float(c), 2) for c in cuts], "black": black, "frozen_from_s": frozen}
