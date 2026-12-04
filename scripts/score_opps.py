#!/usr/bin/env python3
"""Score unscored rows in data/opportunities.csv against opportunities.md (rubric in scholarship-hunt/SKILL.md).

  python3 scripts/score_opps.py [--all] [--dry]
"""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from score import parse_profile  # noqa: E402

ANYWHERE = {"global", "online", "multiple", "various", "anywhere", "worldwide"}


def split(v):
    return [x.strip().lower() for x in re.split(r"[|,;]", v or "") if x.strip()]


def matches(wanted, have):
    """Any wanted word appears in any field the row names (whole words)."""
    return any(re.search(rf"\b{re.escape(w)}\b", h) for w in wanted for h in have)


def lst(p, k):
    v = p.get(k) or []
    return [str(x).lower() for x in (v if isinstance(v, list) else [v])]


def score(row, p, today):
    """Return (score, why) for one row."""
    kind, name = row.get("kind", ""), row.get("name", "")
    if kind not in lst(p, "kinds"):
        return 0, f"{kind or 'unknown kind'} not wanted"
    if matches(lst(p, "exclude"), [name.lower()]):
        return 0, "excluded"
    deadline = row.get("deadline") or ""
    if re.match(r"\d{4}-\d{2}-\d{2}$", deadline) and deadline < today.isoformat() and not row.get("next_open"):
        return 0, f"closed {deadline}"
    cits, me = split(row.get("citizenships")), str(p.get("citizenship") or "").lower()
    if cits and "all" not in cits and me and me not in cits:
        return 0, f"not open to {p['citizenship']}"
    try:
        if float(row.get("min_gpa") or 0) <= 4 and float(row.get("min_gpa") or 0) > float(p.get("gpa") or 4):
            return 0, f"needs GPA {row['min_gpa']}"
    except ValueError:
        pass
    pts, why = 0, []
    if kind == "scholarship":
        levels = split(row.get("degree_levels"))
        if levels and not set(levels) & set(lst(p, "degree_levels")):
            return 0, f"{'/'.join(levels)} only"
        pts += 25 if levels else 10
        why.append("/".join(levels) if levels else "level unclear")
        wanted_fields = lst(p, "fields")
    else:
        pts += 25
        why.append("fellowship")
        wanted_fields = lst(p, "fellowship_fields")
    funding = row.get("funding") or "unknown"
    pts += 25 if funding in lst(p, "funding") else 5 if funding == "unknown" else 10
    why.append(f"{funding} funding")
    pts += 15 if cits else 5
    if cits:
        why.append("open to all" if "all" in cits else f"open to {p['citizenship']}")
    fields = split(row.get("fields"))
    if matches(wanted_fields, fields):
        pts += 20
        why.append("field fits")
    elif not fields or matches(["any", "all fields", "all"], fields):
        pts += 10
    country, dests = (row.get("country") or "").lower(), lst(p, "destinations")
    if not dests or country in dests or country in ANYWHERE:
        pts += 10
        why.append(row.get("country") or "anywhere")
    if deadline == "rolling" or (deadline and deadline >= today.isoformat()):
        pts += 5
        why.append(f"deadline {deadline}")
    elif row.get("next_open"):
        why.append(f"next opens {row['next_open']}")
    return min(pts, 100), ", ".join(why)


def main():
    p = parse_profile((ROOT / "opportunities.md").read_text(encoding="utf-8"))
    store = [sys.executable, str(ROOT / "scripts" / "opps.py")]
    out = subprocess.run(store + ["list"] + ([] if "--all" in sys.argv else ["--unscored"]),
                         capture_output=True, text=True, check=True).stdout
    today = date.today()
    ups = []
    for line in out.splitlines():
        r = json.loads(line)
        s, why = score(r, p, today)
        ups.append(json.dumps({"url": r["url"], "score": s, "why": why}, ensure_ascii=False))
    if "--dry" in sys.argv:
        print("\n".join(ups))
    elif ups:
        subprocess.run(store + ["update"], input="\n".join(ups), text=True, check=True)
    print(f"scored {len(ups)}", file=sys.stderr)


if __name__ == "__main__":
    main()
