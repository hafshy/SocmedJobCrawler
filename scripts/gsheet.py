#!/usr/bin/env python3
"""Rows for the Google Sheet sink. Claude sends them with the Sheets connector (append_values), then marks them.

  python3 scripts/gsheet.py rows        JSON 2D array of rows not yet in the sheet, best first
  python3 scripts/gsheet.py header      the header row (for a new sheet)
  python3 scripts/gsheet.py done        mark those same rows synced to gsheet (run after append succeeds)
"""
import json
import subprocess
import sys
from pathlib import Path

JOBS = [sys.executable, str(Path(__file__).resolve().parent / "jobs.py")]
COLS = ["score", "role", "company", "location", "remote", "visa_reloc", "seniority", "source", "posted_at",
        "found_at", "url", "apply_url", "why", "status"]


def unsynced():
    out = subprocess.run(JOBS + ["list", "--unsynced", "gsheet"], capture_output=True, text=True, check=True).stdout
    return sorted((json.loads(l) for l in out.splitlines()), key=lambda r: -int(r.get("score") or 0))


cmd = sys.argv[1] if len(sys.argv) > 1 else ""
if cmd == "header":
    print(json.dumps([COLS]))
elif cmd == "rows":
    print(json.dumps([[r.get(c, "") for c in COLS] for r in unsynced()], ensure_ascii=False))
elif cmd == "done":
    lines = "\n".join(json.dumps({"url": r["url"]}) for r in unsynced())
    subprocess.run(JOBS + ["synced", "gsheet"], input=lines, text=True, check=True)
else:
    sys.exit(__doc__)
