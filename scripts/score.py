#!/usr/bin/env python3
"""Score unscored rows in data/jobs.csv against profile.md, using the job-hunt rubric.

  python3 scripts/score.py [--all] [--dry]
    --all   rescore every row, not just unscored ones
    --dry   print the updates instead of saving them

Claude reviews the top results afterwards; this script only does the mechanical part.
"""
import csv
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVELS = ["intern", "junior", "mid", "senior", "lead", "staff+"]


def parse_profile(text):
    """Just enough YAML for profile.md: scalars, [inline, lists], one nested map, '- [list]' items."""
    fm = text.split("---")[1]
    out, parent = {}, None

    def val(v):
        v = v.strip()
        if v.startswith("["):
            return [x.strip() for x in v.strip("[]").split(",") if x.strip()]
        return {"true": True, "false": False}.get(v, v)

    for line in fm.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        line = line.split(" #")[0].rstrip()
        indented = line.startswith(" ")
        s = line.strip()
        if indented and parent and s.startswith("- "):
            out[parent] = (out[parent] if isinstance(out[parent], list) else []) + [val(s[2:])]
        elif indented and parent:
            k, _, v = s.partition(":")
            out[parent] = out[parent] if isinstance(out[parent], dict) else {}
            out[parent][k.strip()] = val(v)
        else:
            k, _, v = s.partition(":")
            parent = k.strip()
            out[parent] = val(v) if v.strip() else {}
    return out


def words(ws):
    return re.compile(r"\b(" + "|".join(re.escape(w) for w in ws) + r")\b", re.I) if ws else None


def hit(rx, s):
    return bool(rx and rx.search(s or ""))


def level_of(row):
    s = row.get("seniority") or "mid"
    return "lead" if s == "manager" else s


def score(row, p, hubs, today):
    """Return (score, why, refined_remote) for one row."""
    t, loc, why = row.get("role", ""), row.get("location", ""), []
    country = str(p.get("based_in") or "").lower()
    if hit(words(p.get("exclude")), t):
        return 0, "excluded", None
    # "Saudi nationals only" rules you out; "Indonesian nationals" doesn't, if you're based in Indonesia
    if re.search(r"nationals?|citizens?", t, re.I) and not (country and country[:5] in t.lower()):
        return 0, "restricted to other nationals", None
    if hit(words(p.get("skip_titles")), t):
        return 0, "not a role you want", None
    for points, tier in zip((40, 30, 20), p.get("role_priority") or []):
        if hit(words(tier), t):
            s = points
            why.append(tier[0])
            break
    else:
        return 0, "role not in your list", None

    want_levels = [lv for lv in (p.get("seniority") or []) if lv in LEVELS]
    lv = level_of(row)
    gap = min((abs(LEVELS.index(lv) - LEVELS.index(w)) for w in want_levels), default=0) if lv in LEVELS else 9
    s += 15 if gap == 0 else 5 if gap == 1 else 0
    why.append(lv)

    want = p.get("want") or {}
    remote, visa = row.get("remote", ""), row.get("visa_reloc", "")
    new_remote = None
    local = words(want.get("local") or [])
    home = words(p.get("home_regions") or [])
    is_remote = remote.startswith("remote") or re.search(r"remote|home based|work from home|\bwfh\b", loc, re.I)
    bare = not re.sub(r"remote|home based|work from home|\bwfh\b|full[- ]?time|[^a-z]", "", loc.lower())
    if local and hit(local, loc):
        s += 25
        why.append(local.search(loc).group(0))
    elif want.get("remote_from_home") and is_remote and hit(home, loc):
        s += 25
        why.append("remote incl. your region")
        new_remote = "remote-global" if re.search(r"worldwide|anywhere|global", loc, re.I) else "remote-region"
    elif want.get("remote_from_home") and is_remote and bare:
        s += 10
        why.append("remote, region unclear")
    elif local and not is_remote and country and country in loc.lower():
        s += 15
        why.append(f"{p['based_in']}, city not stated")
    elif is_remote:
        new_remote = "remote-region"
        why.append("remote outside your region")
    elif want.get("relocation_with_visa") and visa in ("visa", "visa+relocation", "relocation"):
        s += 35  # location 25 + visa/relocation bonus 10
        why.append(f"relocation mentioned ({loc.split(',')[0]})")
    elif want.get("relocation_with_visa") and visa != "no-sponsor" and hit(hubs.get(row.get("company")), loc):
        s += 15
        why.append(f"{loc.split(',')[0]}, company known to relocate")
    else:
        why.append(f"{loc.split(',')[0] or 'location ?'}, not a fit")

    if not row.get("posted_at") or row["posted_at"] >= (today - timedelta(days=14)).isoformat():
        s += 10
        why.append("fresh")
    label = row.get("label")
    if label == "insider_referral":
        s += 10
        why.append("insider referral")
    elif label == "aggregator":
        s -= 10
        why.append("reposted by aggregator")
    return max(0, min(s, 100)), ", ".join(why), new_remote if new_remote != remote else None


def load_hubs(path):
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {c["name"]: words(c["relocation_hubs"].split("|"))
                for c in csv.DictReader(f) if (c.get("relocation_hubs") or "").strip()}


def main():
    p = parse_profile((ROOT / "profile.md").read_text(encoding="utf-8"))
    hubs = load_hubs(ROOT / "companies.csv")
    jobs = [sys.executable, str(ROOT / "scripts" / "jobs.py")]
    listed = subprocess.run(jobs + ["list"] + ([] if "--all" in sys.argv else ["--unscored"]),
                            capture_output=True, text=True, check=True).stdout
    updates = []
    for line in listed.splitlines():
        row = json.loads(line)
        s, why, remote = score(row, p, hubs, date.today())
        updates.append({"url": row["url"], "score": s, "why": why, **({"remote": remote} if remote else {})})
    payload = "\n".join(json.dumps(u, ensure_ascii=False) for u in updates)
    if "--dry" in sys.argv:
        print(payload)
    elif updates:
        subprocess.run(jobs + ["update"], input=payload, text=True, check=True)
    print(f"scored {len(updates)} row(s)", file=sys.stderr)


if __name__ == "__main__":
    main()
