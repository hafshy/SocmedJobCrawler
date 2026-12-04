"""Self-check for the store and the ATS heuristics. Run: python3 tests/test_pipeline.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS = os.path.join(ROOT, "scripts", "jobs.py")
spec = importlib.util.spec_from_file_location(
    "fetch_ats", os.path.join(ROOT, ".claude", "skills", "scan-careers", "scripts", "fetch_ats.py"))
fa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fa)


def jobs(cmd, stdin="", env=None):
    r = subprocess.run([sys.executable, JOBS, *cmd], input=stdin, capture_output=True, text=True, env=env, check=True)
    return [json.loads(line) for line in r.stdout.splitlines() if line.strip()]


def test_store():
    with tempfile.TemporaryDirectory() as d:
        env = {**os.environ, "JOBS_CSV": os.path.join(d, "jobs.csv")}
        rows = "\n".join(json.dumps(r) for r in [
            {"url": "https://x.com/a/status/1?s=20&t=abc", "role": "iOS"},
            {"url": "https://x.com/a/status/1", "role": "dupe"},
            {"url": "https://b.io/jobs/2?gh_jid=9&utm_source=li", "role": "Android"},
        ])
        new = jobs(["add"], rows, env)
        assert [r["url"] for r in new] == ["https://x.com/a/status/1", "https://b.io/jobs/2?gh_jid=9"], new
        assert jobs(["add"], rows, env) == []  # second run adds nothing
        jobs(["update"], json.dumps({"url": "https://x.com/a/status/1?t=zzz", "score": 80, "status": "saved"}), env)
        assert [r["role"] for r in jobs(["list", "--unscored"], env=env)] == ["Android"]
        assert [r["score"] for r in jobs(["list", "--status", "saved"], env=env)] == ["80"]
        assert [r["role"] for r in jobs(["list", "--min-score", "50"], env=env)] == ["iOS"]
        jobs(["synced", "mysink"], json.dumps({"url": "https://x.com/a/status/1"}), env)
        jobs(["synced", "gsheet"], json.dumps({"url": "https://x.com/a/status/1"}), env)
        assert [r["role"] for r in jobs(["list", "--unsynced", "mysink"], env=env)] == ["Android"]
        assert jobs(["list", "--status", "saved"], env=env)[0]["synced"] == "mysink|gsheet"


def test_heuristics():
    assert fa.detect_in("https://boards.greenhouse.io/embed/job_board?for=acme") == ("greenhouse", "acme")
    assert fa.detect_in("https://job-boards.greenhouse.io/acme/jobs/1") == ("greenhouse", "acme")
    assert fa.detect_in('<a href="https://jobs.lever.co/foo-bar">') == ("lever", "foo-bar")
    assert fa.detect_in("https://example.com/careers") is None
    assert fa.visa_of("We offer visa sponsorship and relocation support.") == "visa+relocation"
    assert fa.visa_of("We are unable to sponsor visas for this role.") == "no-sponsor"
    assert fa.visa_of("Great team.") == "unknown"
    assert fa.seniority_of("Senior Staff iOS Engineer") == "staff+"
    assert fa.seniority_of("Sr. iOS Developer") == "senior"
    assert fa.seniority_of("iOS Engineer") == ""
    assert fa.remote_of({"location": "Remote - Worldwide"}) == "remote-global"
    assert fa.remote_of({"location": "Remote (APAC)"}) == "remote"
    assert fa.remote_of({"location": "Jakarta", "remote_hint": "hybrid"}) == "hybrid"
    assert fa.has_any("Senior iOS Engineer", ["ios"]) and not fa.has_any("Bios Analyst", ["ios"])
    assert fa.has_any("React Native Developer", ["react native"])


def test_score():
    spec = importlib.util.spec_from_file_location("score", os.path.join(ROOT, "scripts", "score.py"))
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)
    p = sc.parse_profile("""---
role_priority:
  - [ios, swift]
  - [android, mobile]
skip_titles: [product manager]
seniority: [mid]   # comment
based_in: Indonesia
home_regions: [indonesia, apac, worldwide]
want:
  remote_from_home: true
  relocation_with_visa: true
  local: [Jakarta]
exclude: [intern]
---
notes""")
    assert p["role_priority"] == [["ios", "swift"], ["android", "mobile"]] and p["want"]["local"] == ["Jakarta"]
    assert p["seniority"] == ["mid"] and p["want"]["remote_from_home"] is True
    from datetime import date
    today, hubs = date(2026, 12, 3), {"Grab": sc.words(["Singapore"])}
    s = lambda **r: sc.score({"posted_at": "2026-12-01", **r}, p, hubs, today)[0]
    assert s(role="iOS Engineer", location="Jakarta, id") == 40 + 15 + 25 + 10
    assert s(role="Senior Android Engineer", seniority="senior", location="Remote - APAC", remote="remote") == 30 + 5 + 25 + 10
    assert s(role="iOS Engineer", location="Remote Germany", remote="remote") == 40 + 15 + 10
    assert s(role="iOS Engineer", location="Paris", visa_reloc="relocation") == 40 + 15 + 35 + 10
    assert s(role="iOS Engineer", location="Singapore, sg", company="Grab") == 40 + 15 + 15 + 10
    assert s(role="iOS Engineer", location="Singapore, sg", company="Grab", visa_reloc="no-sponsor") == 40 + 15 + 10
    assert s(role="Staff iOS Engineer", seniority="staff+", location="Berlin") == 40 + 0 + 0 + 10
    assert s(role="iOS Intern", location="Jakarta") == 0
    assert s(role="Product Manager, Mobile", location="Jakarta") == 0
    assert s(role="Senior Android Engineer (Saudi National)", location="Riyadh") == 0
    assert s(role="iOS Engineer", location="Jakarta", label="insider_referral") == 100
    assert s(role="iOS Developer (Indonesian nationals)", location="Jakarta") == 90
    assert s(role="iOS Developer (US citizens only)", location="Remote") == 0
    assert s(role="iOS Developer", location="Remote (Work From Home)", remote="remote") == 40 + 15 + 10 + 10
    assert s(role="iOS Developer", location="Indonesia") == 40 + 15 + 15 + 10
    assert s(role="iOS Engineer", location="Berlin", label="aggregator") == 40 + 15 + 10 - 10


def test_opps():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import score_opps as so
    from datetime import date
    p = so.parse_profile("""---
kinds: [scholarship, fellowship]
citizenship: Indonesia
gpa: 3.04
degree_levels: [masters]
funding: [full]
fields: [computer science, hci, digital product]
fellowship_fields: [technology, education]
destinations: [australia, united kingdom]
exclude: [undergraduate]
---""")
    today = date(2026, 12, 4)
    s = lambda **r: so.score(r, p, today)[0]
    full = dict(kind="scholarship", name="Australia Awards", degree_levels="masters", funding="full",
                citizenships="Indonesia|Vietnam", fields="Computer Science|Engineering", country="Australia",
                deadline="2027-04-30")
    assert s(**full) == 25 + 25 + 15 + 20 + 10 + 5
    assert s(**{**full, "deadline": "2026-11-01"}) == 0                      # closed
    assert s(**{**full, "deadline": "2026-11-01", "next_open": "Feb 2027"}) == 100 - 5
    assert s(**{**full, "citizenships": "Vietnam"}) == 0                      # not eligible
    assert s(**{**full, "citizenships": "all"}) == 100
    assert s(**{**full, "degree_levels": "phd"}) == 0
    assert s(**{**full, "min_gpa": "3.5"}) == 0
    assert s(**{**full, "name": "Undergraduate Award"}) == 0
    assert s(kind="fellowship", name="X", funding="full", fields="Technology", country="Global") == 25 + 25 + 5 + 20 + 10
    assert s(kind="job", name="X") == 0
    with tempfile.TemporaryDirectory() as d:
        env = {**os.environ, "OPPS_CSV": os.path.join(d, "o.csv")}
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "opps.py"), "add"], env=env, text=True,
                           input=json.dumps({"url": "https://a.org/x?utm_source=li", "kind": "fellowship", "name": "X"}),
                           capture_output=True, check=True)
        assert json.loads(r.stdout)["url"] == "https://a.org/x" and "kind" in open(env["OPPS_CSV"]).readline()


if __name__ == "__main__":
    test_store()
    test_heuristics()
    test_score()
    test_opps()
    print("ok")
