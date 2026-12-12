"""Finishing: join rendered shots with transitions, lay sound, captions, loudness; one encode.

EDL fields used here (all optional):
  shot:     "trans_in": {"type": "cut|fade|dip|slideleft|wipeleft|circleopen|zoomin|...", "dur": 0.3}   (an xfade name)
            "audio":    {"gain_db": 0, "mute": false}   natural sound of the source, taken at the shot's own time
  captions: [{"text": "...", "t": 0.4, "dur": 2.5, "y": 0.16, "size": 78, "font": "segoeuib",
              "counter": {"from": 180, "to": 545, "fmt": " m"}}]          # t on the OUTPUT timeline; a counter counts up live
  master:   {"music": "music/x.mp3", "music_start": 0, "music_gain_db": -12, "duck_db": 10, "fade_out_s": 1.0,
             "lufs": -14}
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from core import ffmpeg
from core.render import encoder_args

FONTS = {"segoeuib": "C:/Windows/Fonts/segoeuib.ttf", "segoeui": "C:/Windows/Fonts/segoeui.ttf",
         "impact": "C:/Windows/Fonts/impact.ttf", "bahn": "C:/Windows/Fonts/bahnschrift.ttf", "arialbd": "C:/Windows/Fonts/arialbd.ttf"}


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%").replace(",", "\\,")


def caption_filter(c: dict, w: int, h: int, textfile: Path) -> str:
    t0, d = c["t"], c["dur"]
    fade = c.get("fade", 0.25)
    size = c.get("size", 72)
    y = c.get("y", 0.16)
    alpha = f"if(lt(t,{t0}),0,if(lt(t,{t0 + fade}),(t-{t0})/{fade},if(lt(t,{t0 + d - fade}),1,max(0,({t0 + d}-t)/{fade}))))"
    rise = f"{int(size * 0.35)}*(1-min(1,max(0,(t-{t0})/{fade * 1.6})))"
    if "counter" in c:
        k = c["counter"]
        live = f"%{{eif:{k['from']}+({k['to']}-{k['from']})*min(1,max(0,(t-{t0})/{k.get('over', d - fade)})):d}}"
        text = c.get("text", "") + live + k.get("fmt", "")
    else:
        text = c["text"]
    textfile.write_text(text, encoding="utf-8", newline="\n")        # a file: no escaping of the filter graph, any character works
    font = FONTS.get(c.get("font", "segoeuib"), FONTS["segoeuib"])
    parts = [f"fontfile='{font.replace(':', chr(92) + ':')}'", f"textfile='{textfile.as_posix().replace(':', chr(92) + ':')}'", f"fontsize={size}", f"fontcolor={c.get('color', 'white')}",
             f"x=(w-text_w)/2", f"y='h*{y}-{rise}'", f"alpha='{alpha}'", f"borderw={c.get('border', 3)}", "bordercolor=black@0.55",
             "shadowx=0", f"shadowy={max(2, size // 22)}", "shadowcolor=black@0.5", f"enable='between(t,{t0},{t0 + d})'"]
    return "drawtext=" + ":".join(parts)


def assemble(edl: dict, parts: list[Path], plan, ctx, out: Path, log: Path) -> Path:
    shots = edl["shots"]
    n = len(parts)
    w, h, fps = plan.width, plan.height, plan.fps
    out_len = [p_s.duration_s / p_s.speed for p_s in plan.shots]
    inputs: list[str] = []
    count = 0                                   # inputs so far (an input may take several arguments)
    for p in parts:
        inputs += ["-i", str(p)]
        count += 1
    # natural sound, one input per shot that has it
    nat = {}
    for i, (s, fs) in enumerate(zip(shots, plan.shots)):
        spec = s.get("audio", {})
        if spec.get("mute") or fs.speed != 1.0 or edl.get("silent"):
            continue
        rec = ctx.recording(fs.recording)
        args = rec.input_args(ctx.work, fs.start_s, fs.duration_s)
        nat[i] = count
        count += 1
        inputs += ["-t", f"{fs.duration_s + 0.5:.3f}", *args]
    music = edl.get("master", {}).get("music")
    music_idx = None
    if music:
        music_idx = count
        count += 1
        inputs += ["-ss", str(edl["master"].get("music_start", 0)), "-i", music]

    g: list[str] = []
    # --- video: fold the shots together with the transitions
    cur, cur_len = "[0:v]", out_len[0]
    cur = "[0:v]setsar=1[vv0]"
    g.append(cur)
    cur = "[vv0]"
    a_cur = None
    overlaps = [0.0] * n
    for i in range(1, n):
        tr = shots[i].get("trans_in", {"type": "cut"})
        typ, dur = tr.get("type", "cut"), tr.get("dur", 0.0)
        if typ == "cut" or dur <= 0:
            g.append(f"{cur}[{i}:v]concat=n=2:v=1:a=0[vc{i}]")
            cur_len += out_len[i]
        else:
            dur = min(dur, out_len[i] * 0.6, cur_len * 0.6)
            overlaps[i] = dur
            g.append(f"{cur}[{i}:v]xfade=transition={typ}:duration={dur:.3f}:offset={cur_len - dur:.3f}[vc{i}]")
            cur_len += out_len[i] - dur
        cur = f"[vc{i}]"
    total = cur_len
    capdir = ctx.work / "captions"
    capdir.mkdir(parents=True, exist_ok=True)
    vf = [caption_filter(c, w, h, capdir / f"c{i}.txt") for i, c in enumerate(edl.get("captions", []))]
    vf.append("format=yuv420p")
    g.append(f"{cur}{','.join(vf)}[vout]")

    # --- audio: natural sound per shot placed on the timeline with the same overlaps
    starts, t = [], 0.0
    for i in range(n):
        t = t - overlaps[i] if i else 0.0
        starts.append(t)
        t += out_len[i]
    mix = []
    for i, idx in nat.items():
        gain = shots[i].get("audio", {}).get("gain_db", 0)
        fade = min(0.12 + overlaps[i], out_len[i] / 3)
        g.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{out_len[i]:.3f},asetpts=PTS-STARTPTS,"
                 f"volume={gain}dB,afade=t=in:d={fade:.3f},afade=t=out:st={max(out_len[i] - fade, 0):.3f}:d={fade:.3f},"
                 f"adelay={int(starts[i] * 1000)}|{int(starts[i] * 1000)}[n{i}]")
        mix.append(f"[n{i}]")
    master = edl.get("master", {})
    final_a = None
    if mix:
        g.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,atrim=0:{total:.3f}[natmix]")
        final_a = "[natmix]"
    if music_idx is not None:
        mg = master.get("music_gain_db", -12)
        fo = master.get("fade_out_s", 1.0)
        g.append(f"[{music_idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},volume={mg}dB,"
                 f"afade=t=in:d=0.4,afade=t=out:st={max(total - fo, 0):.3f}:d={fo}[mus]")
        if final_a:
            g.append(f"{final_a}asplit=2[nat_a][nat_sc];[mus][nat_sc]sidechaincompress=threshold=0.05:ratio=6:attack=15:release=350[musd];"
                     f"[nat_a][musd]amix=inputs=2:normalize=0:duration=longest[mixed]")
            final_a = "[mixed]"
        else:
            final_a = "[mus]"
    maps = ["-map", "[vout]"]
    if final_a:
        g.append(f"{final_a}loudnorm=I={master.get('lufs', -14)}:TP=-1.5:LRA=9,atrim=0:{total:.3f}[aout]")
        maps += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part.mp4")
    ffmpeg.run([*inputs, "-filter_complex", ";".join(g), *maps, "-r", f"{fps:g}", "-t", f"{total:.3f}",
                *encoder_args("auto", ctx.profile.export), "-movflags", "+faststart", str(tmp)], log=log)
    tmp.replace(out)
    return out
