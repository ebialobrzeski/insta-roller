"""PostToolUse hook: after an edit under studio/ run its tests; a failure goes back to the agent (exit 2)."""
import json
import subprocess
import sys

path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path", "").replace("\\", "/")
if "/studio/" in path and path.endswith(".py"):
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_studio.py", "-q", "-x"], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:] + r.stderr[-500:], file=sys.stderr)
        sys.exit(2)
