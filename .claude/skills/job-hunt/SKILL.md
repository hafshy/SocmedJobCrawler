---
name: job-hunt
description: Daily job-lead run. First time (or "/job-hunt setup") it interviews the user and writes profile.md plus a starter companies.csv. After that it runs the scanners, scores new leads in data/jobs.csv against the profile, and writes a digest. Also marks leads saved/applied/skip. Use when the user says "job hunt", "find me jobs", "run my job scan", "set up my job profile", "mark <job> as applied", or a scheduled run fires.
---

# job-hunt

The entry point. Files live in the project root: `profile.md`, `companies.csv`, `data/jobs.csv`, `digests/`. Run commands from the project root.

Pick the mode from the user's words:
- `setup`, or `profile.md` does not exist → **Setup**
- "mark … applied / saved / skip" → **Status**
- anything else → **Run**

## Setup

Interview with AskUserQuestion (at most 4 questions per call, two calls is fine). Offer choices but let the user type their own. Ask:

1. Roles they want, in priority order (e.g. iOS / Swift, mobile, broader software engineering).
2. Seniority (junior, mid, senior, lead/staff, manager).
3. Where they're based, and which of these they want: remote while staying home, relocation abroad with visa, local onsite/hybrid (which cities).
4. Search languages (English plus the local language, e.g. Bahasa Indonesia).
5. Anything to exclude (industries, contract types, internships).
6. Where results land: `csv` is always on; `gsheet` (Google Sheets connector) is built in. Write it into `sinks`.

Then write `profile.md` in exactly this shape (frontmatter is read by the scripts, keep keys and list syntax):

```markdown
---
roles: [iOS Engineer, Mobile Engineer, Software Engineer]
role_priority:
  - [ios, swift, swiftui]
  - [mobile, android, kotlin, flutter, react native]
  - [software engineer, backend, fullstack]
title_keywords: [ios, swift, swiftui, mobile, android, kotlin, flutter, react native, software engineer, backend, fullstack]
skip_titles: [product manager, compliance, recruiter, designer, sales, marketing]
seniority: [mid, senior]
based_in: Indonesia
home_regions: [indonesia, apac, asia, southeast asia, worldwide, anywhere, global]
want:
  remote_from_home: true
  relocation_with_visa: true
  local: [Jakarta]
languages: [en, id]
exclude: [intern, internship, gambling]
sources: [careers]
sinks: [csv]                # add gsheet, see Run step 5
---
Notes in the user's own words, e.g. "prefer product companies over agencies".
```

`title_keywords` is what job titles are matched against: short lowercase words and phrases, broad enough to catch variants ("ios" catches "Senior iOS Engineer"). Add local-language title words when that language is on (e.g. `pengembang`).

`role_priority` is up to three keyword groups, best first; the first word of each group names it in the score reason. `skip_titles` zeroes titles that match a keyword but aren't the job (e.g. "Product Manager, Mobile"). `home_regions` are words in a remote job's location that mean the user can work from home (their country, region, "worldwide"). Seniority levels: intern, junior, mid, senior, lead, staff+.

### Starter companies

Propose about 20 companies that fit the profile: hire for those roles, and either hire remotely in the user's region, sponsor visas, or are local employers they named. Show the list and let the user cut or add. For each kept company, find its careers page and run

```bash
python3 .claude/skills/scan-careers/scripts/fetch_ats.py detect "<careers url>"
```

and write `companies.csv` (`name,ats,slug,careers_url,relocation_hubs`; `ats=custom` with an empty slug when nothing is detected). `relocation_hubs` lists, `|`-separated, the cities where the company is known to relocate foreign engineers (e.g. `Singapore|Berlin`); leave it empty when unsure. Only fill it if the user wants relocation. Report which ones are on a known ATS and which are custom. Finish by offering a first **Run**.

## Run

1. Run the scanners for the `sources` in `profile.md`:
   - `careers` → the `scan-careers` skill (default scan)
   - `linkedin`, `x`, `threads` → the `scan-social` skill once, with those platforms (use `--since week` for a platform with no row in `data/jobs.csv` from the last 2 days)
   If one scanner fails (e.g. Chrome isn't connected), carry on with the others and list it under "Not read".
2. Score everything unscored with the script (applies the rubric below):
   ```bash
   python3 scripts/score.py
   ```
3. Review only today's rows scoring ≥ 50 (`python3 scripts/jobs.py list --status new`, filter by `found_at` and `score`). The script reads titles and locations only, so fix what it can't see:
   - a role restricted to citizens or a specific visa status, a contract the profile excludes, an employer matching the profile notes (e.g. a crypto exchange) → lower the score
   - `remote` you can classify from what you know of the company → `remote-global` or `remote-region`
   - `visa_reloc` only with real evidence
   Patch them in one call, one JSON object per line, and say what you changed and why in `why`:
   ```bash
   python3 scripts/jobs.py update <<'EOF'
   {"url": "https://...", "score": 20, "why": "iOS, mid, but Saudi nationals only"}
   EOF
   ```
4. Write the digest, then append a `## Not read` section listing `failed:` and unreadable `custom:` companies from the scan, one line each with the reason:
   ```bash
   mkdir -p digests && python3 scripts/jobs.py digest > digests/$(date +%F).md
   ```
5. Send to each extra sink listed in `sinks` (csv is already done). Each only sends rows it hasn't sent before, so re-running is safe.
   - `gsheet`: `python3 scripts/gsheet.py rows`. If it isn't `[]`, append it with the Google Sheets connector's `append_values` (spreadsheet `gsheet_id`, range `Leads!A1`, at most 200 rows per call), then run `python3 scripts/gsheet.py done`. No `gsheet_id` yet: create a sheet with the Drive connector (`create_file`, mime `application/vnd.google-apps.spreadsheet`), append `python3 scripts/gsheet.py header` first, and write the new id into `profile.md`. Connector missing: skip and say so.
   - Any other name: if `scripts/<name>.py` exists (a local add-on, not part of these skills), run `python3 scripts/<name>.py` and report its last line; otherwise say the sink is unknown.
6. Reply with the top 5, the digest path and one line per sink. Never apply, message or contact anyone.

To rescore everything after the user edits `profile.md` or `relocation_hubs`: `python3 scripts/score.py --all`, then review as in step 3.

### Scoring rubric (implemented in `scripts/score.py`)

Start at 0 and add:
- Role match: first `role_priority` entry 40, second 30, third 20, otherwise 0 and stop
- Seniority in `seniority`: 15 (one level off: 5). A title with no level counts as mid; manager counts as lead.
- Location, first match wins:
  - a `local` city: 25
  - remote with a `home_regions` word in the location: 25 (bare "Remote" with no region: 10)
  - remote anywhere else (e.g. "Remote, US only"): 0
  - visa or relocation mentioned and the user wants relocation: 25 + 10
  - a city in the company's `relocation_hubs` (and not `no-sponsor`): 15
- Posted within 14 days (or unknown date): 10
- Social posts: `insider_referral` +10, `aggregator` −10
- Title matches `exclude`, or says nationals/citizens only: 0. Title matches `skip_titles` or no `role_priority` group: 0.
Cap at 100.

## Status

"Mark X as applied" → find the row (`jobs.py list`, match role/company), confirm which one if several match, then:
```bash
printf '%s\n' '{"url": "https://...", "status": "applied"}' | python3 scripts/jobs.py update
```
Valid statuses: `new`, `saved`, `applied`, `skip`. The user may also edit `data/jobs.csv` directly; the scripts keep their edits and any extra columns.
