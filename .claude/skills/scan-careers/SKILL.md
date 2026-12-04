---
name: scan-careers
description: Pull open roles from the company career pages listed in companies.csv (Greenhouse, Lever, Ashby, Workable, SmartRecruiters feeds, or any careers page) and add new matches to data/jobs.csv. Also adds a company to the watch list from a careers URL. Use when the user says "scan careers", "check company career pages", "add <company> to my watch list", or when /job-hunt runs.
---

# scan-careers

Reads `profile.md` and `companies.csv` in the project root, fetches each company's public job feed, keeps titles that match the profile, and appends unseen roles to `data/jobs.csv`. Read-only on the web: it never applies to anything.

Run every command from the project root.

## Before anything

If `profile.md` is missing, stop and tell the user to run `/job-hunt setup` first.

From `profile.md` frontmatter take:
- `title_keywords` → `--keywords` (comma-joined)
- `exclude` → `--exclude` (comma-joined)

## Scan (default)

```bash
python3 .claude/skills/scan-careers/scripts/fetch_ats.py --keywords "ios,swift,mobile" --exclude "intern" | python3 scripts/jobs.py add
```

- Add `--company "<name>"` to scan one company.
- stdout of `jobs.py add` is the new rows (JSON lines). stderr has one `ok:` / `failed:` / `custom:` line per company and a final count.
- `failed:` lines: report them in one line each. A 404 usually means the company changed ATS or slug; offer to re-detect it with the add flow below.
- `custom:` lines (companies with `ats=custom`): fetch that `careers_url` yourself (WebFetch), pick out roles whose title matches `title_keywords` and not `exclude`, and pipe them into the store as JSON lines:

  ```bash
  printf '%s\n' '{"url":"https://...","source":"careers:custom","label":"company_page","company":"Acme","role":"iOS Engineer","location":"Remote","remote":"remote","visa_reloc":"unknown","apply_via":"link"}' | python3 scripts/jobs.py add
  ```

  If the page is rendered by JavaScript and shows no roles, say so and move on. Do not loop on it.

Field values written by the script are rough: `remote` is `remote-global | remote | hybrid | onsite | unknown`, and `visa_reloc` is `visa+relocation | visa | relocation | no-sponsor | unknown`. Scoring in `/job-hunt` refines them.

End with a short summary: new roles per company (company, role, location), plus any failures. Do not score here; `/job-hunt` does that.

## Add a company: `add <url or name>`

1. Given a URL, run:
   ```bash
   python3 .claude/skills/scan-careers/scripts/fetch_ats.py detect "<url>"
   ```
   It prints `ats,slug`, checking the URL itself and then the page's HTML for an embedded job board.
2. Given only a name, find the company's careers page first (web search), then detect.
3. If nothing is detected, add it as `custom` with the careers URL.
4. Append one line to `companies.csv`: `name,ats,slug,careers_url`. Skip if the name is already there.
5. Test it: run the scan with `--company "<name>"` but pipe to `wc -l` instead of the store, and report how many matching roles it has now.

## Rules

- Never edit rows a user has touched (`status` other than `new`) except through `jobs.py update`.
- Keep requests modest: one feed request per company per run. Do not crawl individual job pages for every role.
