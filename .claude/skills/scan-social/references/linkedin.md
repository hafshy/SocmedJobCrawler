# LinkedIn posts

## Search URL

```
https://www.linkedin.com/search/results/content/?keywords=<url-encoded query>&datePosted=%22past-24h%22
```

- `datePosted`: `%22past-24h%22` for daily runs, `%22past-week%22` on the first run or after a gap of more than 2 days.
- Leave out `sortBy` (relevance). `sortBy=%22date_posted%22` (Latest) fills the page with copy-paste recruiter spam.
- Keywords accept `AND`, `OR`, quotes and **one** parenthesised `OR` group. Two `OR` groups in one query return "No results found" (tested Dec 2026). Put the role word outside the group as a single term, and run another query for the next role word.

## Building queries (at most 6 per run)

Take role words from the first two `role_priority` groups in `profile.md` (general software terms flood the results) and phrases from `phrases.md`. `<role>` is one word, e.g. `iOS`.

1. `("my team is hiring" OR "we're hiring" OR "join my team" OR "we are hiring") AND <tier 1 role>`
2. `("visa sponsorship" OR relocation OR "relocation package") AND <tier 1 role>`, only if `relocation_with_visa`
3. `"hiring" AND <tier 1 role> AND (remote OR "work from anywhere" OR APAC)`, only if `remote_from_home`
4. one query per extra language, e.g. Bahasa: `(lowongan OR "kami membuka" OR loker OR dicari) AND <tier 1 role>`. In the Dec 2026 test this was the most productive query for Indonesia.
5. same as 1 with the top tier 2 role (e.g. `android` or `flutter`)
6. same as 4 with the top tier 2 role

Drop the lower-numbered extras first if a run must be shorter.

## Page flow

1. Navigate the tab to the search URL.
2. Read `scripts/linkedin.js` and run it with `javascript_tool` (returns `'ready'`). Re-run it after every navigation.
3. `await __jc.load(2)` to load two more screens.
4. `await __jc.extract()` returns posts with `profile`, `headline`, `age`, `text`, `links`. Author names come back redacted by the tool; use the profile URL slug (`/in/<slug>/`) as `author`.
5. Classify each post (see `classify.md`). For each post you keep, `await __jc.copyLink(i)` gives the permalink (`https://lnkd.in/p/...`), which is the row's `url`. If it returns null twice, skip that post.
6. Wait 3–5 seconds before the next query (`computer` action `wait`).

## Ages to dates

`age` looks like `15m`, `5h`, `3d`, `2w`, `1mo`, `1yr`. Minutes and hours = today; days = today minus n; weeks = 7n days; months = 30n days; years = 365n days. Write `posted_at` as `YYYY-MM-DD`.

## Stop conditions

Stop scanning LinkedIn and tell the user if the page shows a login form, a security check, a CAPTCHA, "unusual activity", or a "you've reached the limit" notice. Do not try to get past it.

## Never click

Follow, Like or any reaction, Comment, Repost, Send, Save, "Seems like AI slop", Report, Connect, Message, or any job "Apply" button. The script's own clicks ("… more" and "Copy link to post") are the only ones allowed.
