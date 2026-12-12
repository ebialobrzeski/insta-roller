"""The Insta360 Media SDK as a project dependency: bootstrap it from the vendor archive, build the stitcher.

    python tools/sdk.py bootstrap            # verify the archive against sdk.lock.json, unpack to sdk/
    python tools/sdk.py build                # cmake + compiler (Visual Studio is found by itself on Windows)
    python tools/sdk.py verify               # the stitcher starts and finds its runtime
    python tools/sdk.py package [--out DIR]  # stitcher + runtime in one folder for a machine without the SDK

The archive is looked for in INSTA_ROLLER_SDK_ARCHIVE, the repository root and ~/Downloads. Nothing of the SDK is
committed (its agreement bars redistribution: see sdk.lock.json), so every checkout runs `bootstrap` once.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = json.loads((ROOT / "sdk.lock.json").read_text(encoding="utf-8"))
PLATFORM = "win64" if sys.platform == "win32" else "linux64"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 24):
            h.update(chunk)
    return h.hexdigest()


def find_archive(platform: str) -> Path:
    name = LOCK["platforms"][platform]["archive"]
    for folder in (os.environ.get("INSTA_ROLLER_SDK_ARCHIVE"), ROOT, Path.home() / "Downloads"):
        if folder and (Path(folder) / name).is_file():
            return Path(folder) / name
    raise SystemExit(f"{name} not found. Put it in the repository root or set INSTA_ROLLER_SDK_ARCHIVE to its folder.")


def sdk_dir(platform: str = PLATFORM) -> Path:
    return ROOT / LOCK["platforms"][platform]["dir"]


def unpack_deb(deb: Path, dest: Path) -> None:
    """Contents of a .deb (an `ar` archive holding data.tar.*) without dpkg, so it also works on Windows."""
    with open(deb, "rb") as f:
        if f.read(8) != b"!<arch>\n":
            raise SystemExit(f"{deb.name} is not a .deb")
        while header := f.read(60):
            name, size = header[:16].decode().strip().rstrip("/"), int(header[48:58])
            if name.startswith("data.tar"):
                with tarfile.open(fileobj=f, mode="r|*") as t:
                    t.extractall(dest, filter="data")
                return
            f.seek(size + size % 2, 1)
    raise SystemExit("no data.tar in the .deb")


def bootstrap(platform: str = PLATFORM, archive: Path | None = None, force: bool = False) -> Path:
    spec, dest = LOCK["platforms"][platform], sdk_dir(platform)
    marker = dest / ".bootstrapped"
    if marker.exists() and marker.read_text() == spec["sha256"] and not force:
        print(f"{dest} is up to date")
        return dest
    archive = archive or find_archive(platform)
    print(f"checking {archive.name} ...", flush=True)
    if (got := sha256(archive)) != spec["sha256"]:
        raise SystemExit(f"{archive.name}: sha256 {got} is not the pinned {spec['sha256']}. Another SDK build? Update sdk.lock.json after checking it.")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(archive) as outer:
        names = [n for n in outer.namelist() if n.endswith(spec["member"])]
        if not names:
            raise SystemExit(f"{spec['member']} is not in {archive.name}")
        if platform == "win64":
            with outer.open(names[0]) as m, tempfile.TemporaryFile() as tmp:
                shutil.copyfileobj(m, tmp, 1 << 24)
                inner = zipfile.ZipFile(tmp)
                inner.extractall(dest, [n for n in inner.namelist() if n.split("/")[0] in ("include", "lib", "bin")])
        else:                           # include/ and models/ from the tarball, the runtime from the .deb inside it
            with outer.open(names[0]) as m, tarfile.open(fileobj=m, mode="r|gz") as t:
                for member in t:
                    rel = member.name.split("/", 1)[-1]
                    if rel.startswith(("include/", "models/")) or rel == "include":
                        t.extract(member, dest / "tarball", filter="data")
                    elif rel.endswith(".deb"):
                        t.extract(member, dest / "tarball", filter="data")
            deb = next((dest / "tarball").rglob("*.deb"))
            unpack_deb(deb, dest / "root")
            deb.unlink()
    marker.write_text(spec["sha256"])
    print(f"unpacked to {dest}")
    return dest


def linux_paths(dest: Path) -> tuple[Path, Path]:
    """(install prefix with lib/libMediaSDK.so, include folder) of a bootstrapped Linux SDK."""
    prefix = next((dest / "root" / "opt").glob("MediaSDK-*"))
    include = next(p for p in (dest / "tarball").glob("*/include") if p.is_dir())
    return prefix, include


def vs_env() -> dict[str, str]:
    """Environment of a Visual Studio x64 prompt (Windows only), found with vswhere."""
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.exists():
        raise SystemExit("Visual Studio 2022 Build Tools (workload 'Desktop development with C++') are not installed")
    root = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                           "-property", "installationPath"], capture_output=True, text=True, check=True).stdout.strip()
    out = subprocess.run(f'"{root}\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul && set', shell=True, capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def build(platform: str = PLATFORM) -> Path:
    dest = bootstrap(platform)
    out = ROOT / "stitcher" / "build"
    env = vs_env() if platform == "win64" else dict(os.environ)
    if platform == "win64":
        args = ["-A", "x64", f"-DINSTA_MEDIA_SDK_DIR={dest}"]
    else:
        prefix, include = linux_paths(dest)
        args = [f"-DINSTA_MEDIA_SDK_DIR={prefix}", f"-DINSTA_MEDIA_SDK_INCLUDE_DIR={include}"]
    cmake = shutil.which("cmake", path=env.get("PATH")) or "cmake"
    subprocess.run([cmake, "-S", str(ROOT / "stitcher"), "-B", str(out), *args], env=env, check=True)
    subprocess.run([cmake, "--build", str(out), "--config", "Release", "-j"], env=env, check=True)
    return verify()


def verify() -> Path:
    from core import stitch
    exe = stitch.find_exe()
    if exe is None:
        raise SystemExit("no insta-stitcher built: run `python tools/sdk.py build`")
    res = subprocess.run([str(exe), "--version"], capture_output=True, text=True, cwd=exe.parent)
    print(res.stdout.strip() or res.stderr.strip())
    if res.returncode:
        raise SystemExit(f"{exe} does not start (exit {res.returncode}): a runtime library is missing next to it")
    return exe


def package(out: Path) -> None:
    exe = verify()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(exe.parent, out / "stitcher", dirs_exist_ok=True)
    print(f"stitcher and runtime in {out / 'stitcher'}; set INSTA_ROLLER_STITCHER={out / 'stitcher' / exe.name} (private use: the SDK may not be redistributed)")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["bootstrap", "build", "verify", "package"])
    p.add_argument("--platform", choices=list(LOCK["platforms"]), default=PLATFORM)
    p.add_argument("--archive", type=Path)
    p.add_argument("--force", action="store_true")
    p.add_argument("--out", type=Path, default=ROOT / "dist")
    a = p.parse_args()
    {"bootstrap": lambda: bootstrap(a.platform, a.archive, a.force), "build": lambda: build(a.platform),
     "verify": verify, "package": lambda: package(a.out)}[a.command]()
