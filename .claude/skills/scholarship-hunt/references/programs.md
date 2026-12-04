# Program pages

Official pages are the source of truth for dates and eligibility. Social posts point at programs; this file is how you confirm them.

## Each run

For each row in `programs.csv`, fetch the `url` with WebFetch (one request per page). Ask for: whether applications are open, the deadline for the current cycle, the intake year, eligible citizenships, degree levels, fields, what the funding covers, minimum GPA / English score / work experience, and the apply link.

- `kind=scholarship` or `fellowship`: write one row. `url` = the program page, `source` = `programs`, `label` = `official`.
- `kind=list`: the page names many programs. Keep only those that pass the profile (kind, citizenship, degree level, field), and write one row each with `label` = `listing`. Prefer the program's own page as `url` when the listing links to it; open that page only for the top few (at most 5 per listing per run).
- A page that shows nothing useful (rendered by JavaScript, a login, an error): try once in Chrome with `get_page_text` if Claude in Chrome is connected, otherwise list it under "Not read" and move on.

## Dates

- `deadline`: only a date the page states for the current cycle, as `YYYY-MM-DD`, or `rolling`. Never guess one.
- Closed, or the next cycle not announced: leave `deadline` empty and set `next_open` to what the page says, or to last cycle's opening month (`~Aug 2027`) when it is a yearly program.
- `cycle_year`: the intake year the call is for (e.g. a 2027 call for September 2028 entry is `2028`).

## Updates

A program already in the store (same `url`) is not added again. When its deadline, `next_open` or `cycle_year` changed, patch the row:

```bash
printf '%s\n' '{"url": "https://www.chevening.org/scholarships/", "deadline": "2027-11-05", "next_open": "", "cycle_year": "2028"}' | python3 scripts/opps.py update
```

Then rescore it with `python3 scripts/score_opps.py --all` at the end of the run (cheap: it is a local script).
