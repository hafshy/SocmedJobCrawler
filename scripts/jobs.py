#!/usr/bin/env python3
"""The one job store: data/jobs.csv. Every scanner pipes JSON lines into it.

  ... | jobs.py add             append unseen rows (dedupe by URL), print the new ones
  jobs.py list [--unscored] [--status new] [--unsynced SINK] [--min-score N]
  jobs.py synced SINK            mark rows (JSON lines with "url" on stdin) as sent to SINK
  ... | jobs.py update          patch rows by URL, e.g. {"url": "...", "score": 82, "why": "..."}
  jobs.py digest [YYYY-MM-DD]   Markdown digest of rows found that day (default today)

Path override for tests: JOBS_CSV=/tmp/x.csv
"""
import csv
import json
import os
import sys
from datetime import date
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

PATH = os.environ.get("JOBS_CSV") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "jobs.csv")
COLS = ["url", "source", "label", "found_at", "posted_at", "author", "author_title",
        "company", "role", "seniority", "location", "remote", "visa_reloc",
        "apply_via", "apply_url", "score", "why", "status", "synced"]
TRACKING = {"trk", "trackingId", "refId", "lipi", "s", "t", "ref", "source", "rcm"}


def norm(url):
    s = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(s.query) if not k.startswith("utm_") and k not in TRACKING]
    return urlunsplit((s.scheme, s.netloc.lower(), s.path.rstrip("/"), urlencode(q), ""))


def load():
    if not os.path.exists(PATH):
        return [], list(COLS)
    with open(PATH, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        rows = list(r)
    # keep any columns the user added by hand
    return rows, COLS + [c for c in (r.fieldnames or []) if c not in COLS]


def save(rows, cols):
    os.makedirs(os.path.dirname(PATH) or ".", exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, PATH)  # atomic: a crash never leaves a half-written store


def stdin_rows():
    for n, line in enumerate(sys.stdin, 1):
        if line.strip():
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                print(f"skipped bad line {n}: {e}", file=sys.stderr)


def emit(r):
    print(json.dumps({k: v for k, v in r.items() if v not in ("", None)}, ensure_ascii=False))


def add():
    rows, cols = load()
    seen = {norm(r["url"]) for r in rows}
    new = []
    for j in stdin_rows():
        if not j.get("url"):
            continue
        u = norm(j["url"])
        if u in seen:
            continue
        seen.add(u)
        new.append({**j, "url": u, "found_at": date.today().isoformat(), "status": j.get("status") or "new"})
    save(rows + new, cols)
    for r in new:
        emit(r)
    print(f"{len(new)} new, {len(rows) + len(new)} total", file=sys.stderr)


def update():
    rows, cols = load()
    by_url = {norm(r["url"]): r for r in rows}
    missing = 0
    for j in stdin_rows():
        r = by_url.get(norm(j.get("url", "")))
        if r is None:
            missing += 1
            continue
        r.update({k: str(v) for k, v in j.items() if k != "url" and k in cols})
    save(rows, cols)
    print(f"updated, {missing} url(s) not found", file=sys.stderr)


def list_rows(args):
    rows, _ = load()
    for r in rows:
        if "--unscored" in args and r.get("score"):
            continue
        if "--status" in args and r.get("status") != args[args.index("--status") + 1]:
            continue
        if "--unsynced" in args and args[args.index("--unsynced") + 1] in (r.get("synced") or "").split("|"):
            continue
        if "--min-score" in args and int(r.get("score") or 0) < int(args[args.index("--min-score") + 1]):
            continue
        emit(r)


def mark_synced(sink):
    rows, cols = load()
    by_url = {norm(r["url"]): r for r in rows}
    n = 0
    for j in stdin_rows():
        r = by_url.get(norm(j.get("url", "")))
        if r is not None:
            done = [s for s in (r.get("synced") or "").split("|") if s]
            if sink not in done:
                r["synced"] = "|".join(done + [sink])
                n += 1
    save(rows, cols)
    print(f"{n} row(s) marked synced to {sink}", file=sys.stderr)


def digest(day):
    rows, _ = load()
    rows = sorted((r for r in rows if r.get("found_at") == day), key=lambda r: -int(r.get("score") or 0))
    sc = lambda r: int(r.get("score") or 0)
    top = [r for r in rows if sc(r) >= 60]
    mid = [r for r in rows if 40 <= sc(r) < 60]
    unscored = sum(1 for r in rows if not r.get("score"))

    def line(r):
        bits = [r.get("location") or "?", r.get("remote") or "?", r.get("visa_reloc") or "?"]
        return f"- [{r['role'].strip()} — {r.get('company') or r.get('author') or '?'}]({r['url']}) · " \
               f"{' · '.join(bits)} · {r.get('score') or '-'} — {r.get('why', '')}"

    out = [f"# Job digest — {day}", "",
           f"{len(rows)} new · {len(top)} scored ≥ 60 · {len(mid)} at 40–59" + (f" · {unscored} unscored" if unscored else ""),
           "", "## Top leads (≥ 60)", ""] + ([line(r) for r in top] or ["None today."]) + \
          ["", "## Worth a look (40–59)", ""] + ([line(r) for r in mid] or ["None today."]) + \
          ["", "## Below 40", "", f"{len(rows) - len(top) - len(mid)} roles."]
    print("\n".join(out))


if __name__ == "__main__":
    cmd, rest = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "add":
        add()
    elif cmd == "update":
        update()
    elif cmd == "list":
        list_rows(rest)
    elif cmd == "synced" and rest:
        mark_synced(rest[0])
    elif cmd == "digest":
        digest(rest[0] if rest else date.today().isoformat())
    else:
        sys.exit(__doc__)
