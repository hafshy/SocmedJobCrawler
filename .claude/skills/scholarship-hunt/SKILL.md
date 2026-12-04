---
name: scholarship-hunt
description: Find scholarships and fellowships the same way job-hunt finds jobs. First time (or "/scholarship-hunt setup") it interviews the user and writes opportunities.md plus a starter programs.csv. After that it checks official program pages and scans LinkedIn, X and Threads posts, scores everything against the profile and writes a digest. Also marks entries saved/applied/skip. Use when the user says "scholarship hunt", "find scholarships", "find fellowships", "beasiswa", "check scholarship deadlines", or a scheduled run fires.
---

# scholarship-hunt

Files live in the project root: `opportunities.md` (profile), `programs.csv` (watch list), `data/opportunities.csv` (store), `digests/`. Run commands from the project root. Read-only everywhere: never apply, register, subscribe, message or comment.

Pick the mode from the user's words:
- `setup`, or `opportunities.md` does not exist → **Setup**
- "mark … applied / saved / skip" → **Status**
- anything else → **Run**

## Setup

Interview with AskUserQuestion (at most 4 questions per call). Offer choices and let the user type their own:

1. Scholarships, fellowships, or both.
2. Citizenship, and for scholarships: degree level (bachelors, masters, phd), funding needed (full, partial, tuition), GPA (4.0 scale), English test and band, years of work experience, target start year.
3. Fields of study (scholarships) and fellowship themes (e.g. technology, education, climate, policy, journalism).
4. Destination countries, or anywhere. Search languages (English plus the local language, e.g. Bahasa Indonesia). Anything to exclude.

Then write `opportunities.md` in exactly this shape (the scripts read the frontmatter):

```markdown
---
kinds: [scholarship, fellowship]
citizenship: Indonesia
degree_levels: [masters]
funding: [full]
gpa: 3.4
english: IELTS 7.0
work_years: 2
start_year: 2027
fields: [computer science, informatics, hci, human-computer interaction, digital product, innovation management]
fellowship_fields: [technology, education, sustainability]
destinations: [australia, united kingdom, netherlands]   # leave [] for anywhere
languages: [en, id]
exclude: [undergraduate, bachelor, high school]
sources: [programs, linkedin, x, threads]
sinks: [csv]                # add gsheet, see Run step 6
---
Notes in the user's own words.
```

`fields` and `fellowship_fields` are matched as whole words against the fields a program names, so add short synonyms (`hci`, `informatics`, `software`). Countries are full English names in lowercase.

### Starter programs

Propose about 20 programs that fit: national and government schemes open to the user's citizenship (for Indonesia: LPDP, Australia Awards, Chevening, Fulbright, MEXT, GKS/KGSP, DAAD, Erasmus Mundus, Swedish Institute, StuNed/OKP, New Zealand Manaaki, Commonwealth), university awards in the destinations, and fellowships that fit the themes. Show the list, let the user cut or add, find each official page and write `programs.csv`:

```
name,kind,provider,country,url
Chevening Scholarships,scholarship,UK Government (FCDO),United Kingdom,https://www.chevening.org/scholarships/
```

`kind` is `scholarship`, `fellowship`, or `list` for a curated listing page (an official portal or a well-kept aggregator) that names many programs. Finish by offering a first **Run**.

## Run

1. **Programs.** Follow `references/programs.md`: open each page in `programs.csv`, record the current cycle.
2. **Social.** For each of `linkedin`, `x`, `threads` in `sources`, follow `references/social.md`. It reuses the `scan-social` skill's page scripts and platform files.
3. Save every kept row in one call per source, one JSON object per line (fields in `references/classify.md`):
   ```bash
   python3 scripts/opps.py add <<'EOF'
   {"url": "https://www.chevening.org/scholarships/", "source": "programs", "label": "official", "kind": "scholarship", "name": "Chevening Scholarships", "provider": "UK Government (FCDO)", "country": "United Kingdom", "degree_levels": "masters", "fields": "all", "funding": "full", "covers": "tuition|stipend|flights", "citizenships": "Indonesia", "deadline": "", "next_open": "Aug 2027", "cycle_year": "2028", "apply_url": "https://www.chevening.org/scholarships/"}
   EOF
   ```
   The store drops URLs it has already seen. For a program already in the store whose dates changed, patch it with `python3 scripts/opps.py update` instead.
4. Score: `python3 scripts/score_opps.py`. Then look at today's rows scoring ≥ 50 (`python3 scripts/opps.py list --status new`, filter by `found_at`) and fix what the script can't see from the fields, e.g. an age limit or a work-experience minimum the user misses: patch `score` and `why` with `opps.py update`.
5. Digest: `mkdir -p digests && python3 scripts/opps.py digest > digests/$(date +%F)-scholarships.md`, then append a `## Not read` section for pages or platforms that failed, one line each.
6. Sinks listed in `sinks` (csv is done):
   - `gsheet`: same as job-hunt's sink, but rows come from the store with `python3 scripts/opps.py list --unsynced gsheet`, go to a tab named `Scholarships` (create it with `update_spreadsheet` → `addSheet` if missing) in the sheet `gsheet_id` from `profile.md` or this file, and are marked with `python3 scripts/opps.py synced gsheet` (JSON lines with `url`). Columns: score, kind, name, provider, country, degree_levels, funding, deadline, next_open, url, why, status.
   - Any other name: if `scripts/<name>.py` exists (a local add-on, not part of these skills), run `python3 scripts/<name>.py opportunities` and report its last line.
7. Reply with the top 5 (name, provider, deadline, score, link), the closest deadlines in the next 30 days, the digest path and one line per sink.

### Scoring rubric (scripts/score_opps.py)

Score 0 when: the kind isn't wanted, the name matches `exclude`, the deadline has passed and no next opening is known, the citizenship list is known and leaves the user out, the minimum GPA is above the user's, or a scholarship's degree levels are known and none is wanted.

Otherwise add:
- Degree level wanted 25 (not stated 10); fellowships get 25 for being wanted
- Funding in `funding` 25 (other known funding 10, unknown 5)
- Citizenship confirmed (open to all or lists the user's) 15, unknown 5
- Field or theme matches 20 (open to any field or not stated 10)
- Country in `destinations`, global/online, or no destinations set 10
- Deadline still ahead or rolling 5

## Status

"Mark X as applied" → find the row (`opps.py list`, match the name), confirm if several match, then:
```bash
printf '%s\n' '{"url": "https://...", "status": "applied"}' | python3 scripts/opps.py update
```
Valid statuses: `new`, `saved`, `applied`, `skip`.
