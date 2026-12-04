#!/usr/bin/env python3
"""Fetch open roles from public ATS job feeds and print matches as JSON lines.

  fetch_ats.py --keywords "ios,swift,mobile" [--exclude "intern"] [--company NAME] [--companies companies.csv]
  fetch_ats.py detect URL        -> prints "ats,slug" (checks the URL, then the page's HTML)

Pipe into the store:  fetch_ats.py --keywords ... | python3 scripts/jobs.py add
Companies with ats=custom are skipped and listed on stderr for Claude to fetch by hand.
"""
import argparse
import csv
import html
import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (compatible; job-crawler)"}


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace") if raw else json.load(r)


def text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(s or "")))).strip()


def iso(v):
    if v in (None, ""):
        return ""
    if isinstance(v, (int, float)):  # Lever: epoch milliseconds
        return datetime.fromtimestamp(v / 1000, timezone.utc).date().isoformat()
    return str(v)[:10]


def place(*parts):
    return ", ".join(p for p in parts if p)


# --- one function per ATS: yield dicts with url, role, location, posted_at, desc, remote_hint ---

def greenhouse(slug):
    for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")["jobs"]:
        yield dict(url=j["absolute_url"], role=j["title"], location=(j.get("location") or {}).get("name", ""),
                   posted_at=iso(j.get("first_published") or j.get("updated_at")), desc=text(j.get("content")))


def lever(slug):  # ponytail: global Lever only; EU tenants live on api.eu.lever.co
    for j in get(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
        c = j.get("categories") or {}
        yield dict(url=j["hostedUrl"], role=j["text"],
                   location=c.get("location") or ", ".join(c.get("allLocations") or []),
                   posted_at=iso(j.get("createdAt")), remote_hint=j.get("workplaceType", ""),
                   desc=f"{j.get('descriptionPlain', '')} {j.get('additionalPlain', '')}")


def ashby(slug):
    for j in get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")["jobs"]:
        yield dict(url=j["jobUrl"], role=j["title"], location=j.get("location", ""),
                   posted_at=iso(j.get("publishedAt")), desc=j.get("descriptionPlain", ""),
                   remote_hint="remote" if j.get("isRemote") else j.get("workplaceType", ""))


def workable(slug):
    for j in get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true")["jobs"]:
        yield dict(url=j.get("url") or f"https://apply.workable.com/{slug}/j/{j['shortcode']}/", role=j["title"],
                   location=place(j.get("city"), j.get("country")),
                   posted_at=iso(j.get("published_on") or j.get("created_at")), desc=text(j.get("description")),
                   remote_hint="remote" if j.get("telecommuting") else "")


def smartrecruiters(slug):  # list endpoint has no description, so visa/relocation stays unknown
    off = 0
    while True:
        d = get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset={off}")
        for j in d.get("content", []):
            loc = j.get("location") or {}
            yield dict(url=f"https://jobs.smartrecruiters.com/{slug}/{j['id']}", role=j["name"],
                       location=place(loc.get("city"), loc.get("country")), posted_at=iso(j.get("releasedDate")),
                       desc="", remote_hint="remote" if loc.get("remote") else "")
        off += 100
        if not d.get("content") or off >= d.get("totalFound", 0):
            break


ATS = {f.__name__: f for f in (greenhouse, lever, ashby, workable, smartrecruiters)}

PATTERNS = [
    ("greenhouse", r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board(?:/js)?\?for=)?([\w-]+)"),
    ("lever", r"jobs\.lever\.co/([\w-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/([\w.%-]+)"),
    ("workable", r"apply\.workable\.com/([\w-]+)"),
    ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([\w-]+)"),
]


def detect_in(s):
    # a page can link several boards (old slugs, partners); the one it links most is the real one
    hits = Counter((ats, m.group(1)) for ats, pat in PATTERNS for m in re.finditer(pat, s)
                   if m.group(1) not in ("embed", "api", "v1"))
    return hits.most_common(1)[0][0] if hits else None


def detect(url):
    found = detect_in(url)
    if not found:
        try:
            found = detect_in(get(url, raw=True))
        except Exception as e:
            print(f"could not load {url}: {e}", file=sys.stderr)
    return found


# --- cheap heuristics; Claude refines them when scoring ---

def remote_of(j):
    s = f"{j.get('remote_hint', '')} {j.get('location', '')}".lower()
    if "hybrid" in s:
        return "hybrid"
    if re.search(r"anywhere|worldwide|global", s):
        return "remote-global"
    if "remote" in s:
        return "remote"  # region unknown; Claude decides global vs region from the description
    return "onsite" if j.get("location") else "unknown"


NO_SPONSOR = re.compile(
    r"(?:unable|not able|cannot|can't|can not|do not|don't|won't|will not|are not|is not) (?:\w+ ){0,3}sponsor"
    r"|no (?:visa )?sponsorship|without (?:visa )?sponsorship")
SPONSOR = re.compile(r"visa sponsor|sponsor(?:ship)? (?:\w+ ){0,3}visa|sponsor (?:your |a )?work permit")


def visa_of(desc):
    d = desc.lower()
    if NO_SPONSOR.search(d):
        return "no-sponsor"
    v, r = bool(SPONSOR.search(d)), "relocat" in d  # ponytail: "no relocation" counts as relocation; rare
    return "visa+relocation" if v and r else "visa" if v else "relocation" if r else "unknown"


SENIORITY = [("intern", "intern"), ("junior", "junior"), ("jr", "junior"), ("principal", "staff+"),
             ("staff", "staff+"), ("head", "lead"), ("lead", "lead"), ("manager", "manager"),
             ("senior", "senior"), ("sr", "senior")]


def seniority_of(title):
    for word, level in SENIORITY:
        if re.search(rf"\b{word}\b", title, re.I):
            return level
    return ""


def has_any(title, words):
    return any(re.search(rf"\b{re.escape(w)}\b", title, re.I) for w in words)


def row(company, ats, j):
    return dict(url=j["url"], source=f"careers:{ats}", label="company_page", company=company, role=j["role"],
                seniority=seniority_of(j["role"]), location=j.get("location", ""), remote=remote_of(j),
                visa_reloc=visa_of(j.get("desc", "")), posted_at=j.get("posted_at", ""), apply_via="link")


def split(s):
    return [w.strip() for w in (s or "").split(",") if w.strip()]


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "detect":
        found = detect(sys.argv[2])
        sys.exit(print(",".join(found)) if found else "no known ATS found")
    p = argparse.ArgumentParser()
    p.add_argument("--keywords", required=True, help="comma list matched against job titles")
    p.add_argument("--exclude", default="")
    p.add_argument("--company", help="only this company name")
    p.add_argument("--companies", default="companies.csv")
    a = p.parse_args()
    keep, drop = split(a.keywords), split(a.exclude)
    with open(a.companies, newline="", encoding="utf-8") as f:
        companies = [c for c in csv.DictReader(f) if not a.company or c["name"].lower() == a.company.lower()]
    for c in companies:
        ats = (c.get("ats") or "").strip().lower()
        if ats not in ATS:
            print(f"custom: {c['name']} {c.get('careers_url', '')}", file=sys.stderr)
            continue
        try:
            n = 0
            for j in ATS[ats](c["slug"].strip()):
                if has_any(j["role"], keep) and not has_any(j["role"], drop):
                    print(json.dumps(row(c["name"], ats, j), ensure_ascii=False))
                    n += 1
            print(f"ok: {c['name']} {n} match(es)", file=sys.stderr)
        except Exception as e:  # one broken board never stops the rest
            print(f"failed: {c['name']} ({ats}/{c['slug']}): {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
