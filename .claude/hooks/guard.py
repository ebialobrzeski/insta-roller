"""PreToolUse hook: footage is read-only, secrets and the licensed SDK never change. Exit 2 blocks the edit."""
import json
import re
import sys

BLOCK = re.compile(r"(\.(insv|insp|lrv)$|(^|/)\.env($|\.)|\.zip$|(^|/)sdk/|(^|/)stitcher/build/|(^|/)sdk\.lock\.json$)", re.I)

path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path", "").replace("\\", "/")
if BLOCK.search(path):
    print(f"Blocked: {path} is footage, a secret or licensed SDK material (CLAUDE.md hard rules). Write to work/ instead; edit sdk.lock.json only on the user's say-so.", file=sys.stderr)
    sys.exit(2)
