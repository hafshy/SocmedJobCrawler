# SocmedJobCrawler

Claude Code skills that find job leads outside job portals (hiring posts on LinkedIn, X and Threads, plus company career pages on Greenhouse, Lever, Ashby, Workable and SmartRecruiters), and scholarships and fellowships the same way. Leads are deduped, scored 0–100 against your own profile and written to `data/jobs.csv`, with a daily Markdown digest.

| Skill | What it does |
|---|---|
| `/job-hunt` | Entry point. First run interviews you and writes `profile.md` and `companies.csv`. Later runs scan, score, write `digests/YYYY-MM-DD.md` and push to your sinks. Also "mark X as applied". |
| `/scan-careers` | Reads the public job feeds of the companies in `companies.csv`. `add <careers url>` adds a company. |
| `/scan-social` | Searches LinkedIn, X and Threads in your own signed-in Chrome (Claude in Chrome), read-only. Drops job seekers, bait and scams. |
| `/scholarship-hunt` | The same for scholarships and fellowships: checks official program pages in `programs.csv` and scholarship/fellowship posts on LinkedIn, X and Threads, scores them against `opportunities.md` (degree level, funding, citizenship, field, destination, deadline) and writes `digests/YYYY-MM-DD-scholarships.md`. Store: `data/opportunities.csv`. |

## Get started

1. Clone this repo and open the folder in Claude Code.
2. Run `/job-hunt`. It asks about roles, seniority, where you're based and want to work, languages and exclusions, then proposes companies to watch. See `profile.example.md` and `companies.example.csv` for the format.
3. Run `/job-hunt` again whenever you want new leads, or schedule it daily.
4. For scholarships and fellowships, run `/scholarship-hunt` (see `opportunities.example.md` and `programs.example.csv`).

Social scans need the Claude in Chrome extension and you signed in to each site yourself. They never like, message, follow or apply.

## Sinks

Set `sinks` in `profile.md`. Each sink only receives rows it hasn't had before.

- `csv`: always on (`data/jobs.csv`).
- `gsheet`: appends to a Google Sheet via the Google Sheets and Drive connectors. The first push creates the sheet.
- Anything else: drop your own `scripts/<name>.py` in and add `<name>` to `sinks`; the run calls it. It can read unsent rows with `python3 scripts/jobs.py list --unsynced <name>` and mark them with `python3 scripts/jobs.py synced <name>`.

## Notes

- Scripts are Python 3 standard library only. Self-check: `python3 tests/test_pipeline.py`. Scholarship store and scorer: `scripts/opps.py`, `scripts/score_opps.py`.
- `profile.md`, `opportunities.md`, `companies.csv`, `programs.csv`, `data/`, `digests/` and `.env` are git-ignored: your data stays local.
- Search languages are a profile setting; English and Bahasa Indonesia phrase lists ship in `scan-social/references/phrases.md`, and adding a language is a text edit.

MIT licensed.
