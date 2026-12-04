#!/usr/bin/env python3
"""The scholarship and fellowship store: data/opportunities.csv. Same commands as jobs.py, own columns and digest.

  ... | opps.py add             append unseen rows (dedupe by URL), print the new ones
  opps.py list [--unscored] [--status new] [--unsynced SINK] [--min-score N]
  opps.py synced SINK            mark rows (JSON lines with "url" on stdin) as sent to SINK
  ... | opps.py update          patch rows by URL
  opps.py digest [YYYY-MM-DD]   Markdown digest of rows found that day (default today)

Path override for tests: OPPS_CSV=/tmp/x.csv
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs  # noqa: E402  (same store logic, different file and columns)

jobs.PATH = os.environ.get("OPPS_CSV") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "opportunities.csv")
jobs.COLS = ["url", "source", "label", "found_at", "posted_at", "author", "author_title",
             "kind", "name", "provider", "country", "degree_levels", "fields", "funding", "covers",
             "citizenships", "min_gpa", "deadline", "next_open", "cycle_year", "apply_url",
             "score", "why", "status", "synced"]


def digest(day):
    rows, _ = jobs.load()
    sc = lambda r: int(r.get("score") or 0)
    rows = sorted((r for r in rows if r.get("found_at") == day), key=lambda r: -sc(r))
    top, mid = [r for r in rows if sc(r) >= 60], [r for r in rows if 40 <= sc(r) < 60]

    def line(r):
        bits = [r.get("kind") or "?", r.get("country") or "?", r.get("funding") or "?",
                f"deadline {r.get('deadline') or r.get('next_open') or '?'}"]
        return f"- [{r['name'].strip()} — {r.get('provider') or '?'}]({r.get('apply_url') or r['url']}) · " \
               f"{' · '.join(bits)} · {r.get('score') or '-'} — {r.get('why', '')}"

    out = [f"# Scholarship & fellowship digest — {day}", "",
           f"{len(rows)} new · {len(top)} scored ≥ 60 · {len(mid)} at 40–59", "",
           "## Top (≥ 60)", ""] + ([line(r) for r in top] or ["None today."]) + \
          ["", "## Worth a look (40–59)", ""] + ([line(r) for r in mid] or ["None today."]) + \
          ["", "## Below 40", "", f"{len(rows) - len(top) - len(mid)} found."]
    print("\n".join(out))


if __name__ == "__main__":
    cmd, rest = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "add":
        jobs.add()
    elif cmd == "update":
        jobs.update()
    elif cmd == "list":
        jobs.list_rows(rest)
    elif cmd == "synced" and rest:
        jobs.mark_synced(rest[0])
    elif cmd == "digest":
        digest(rest[0] if rest else date.today().isoformat())
    else:
        sys.exit(__doc__)
