# Social posts: LinkedIn, X, Threads

Same browser method as the `scan-social` skill. Read these first and follow them for everything except the queries and classification:

- `.claude/skills/scan-social/SKILL.md` (tab setup, pacing, login and stop rules, never-click list)
- `.claude/skills/scan-social/references/linkedin.md`, `x.md`, `threads.md` (search URLs, page flow, no-script fallback, ages to dates)
- the page scripts in `.claude/skills/scan-social/scripts/`

Classify with `classify.md` in this folder, not scan-social's. Use a date window of a week (LinkedIn `past-week`, X `since:` 7 days back): scholarship calls are posted less often than jobs and stay open for weeks.

## Queries

Theme words come from `fields` / `fellowship_fields` in `opportunities.md`; `<level>` is the first `degree_levels` value (e.g. `masters`). Run only the kinds in `kinds`.

### LinkedIn (at most 5)

1. `("fully funded" OR "full scholarship") AND <level>`
2. `("applications are open" OR "call for applications" OR "now accepting applications") AND fellowship`
3. `(fellowship OR "fellows program") AND <top fellowship theme>`
4. Bahasa, if `id` is in `languages`: `(beasiswa OR "beasiswa S2" OR "beasiswa penuh") AND <first destination or "luar negeri">`
5. `("scholarship" OR "studentship") AND <top field>`

### X (at most 3)

1. `("fully funded" OR "full scholarship") (masters OR "master's" OR MSc) -filter:retweets since:<date>`
2. `("call for applications" OR "applications open") fellowship -filter:retweets min_faves:3 since:<date>`
3. `(beasiswa) (S2 OR "luar negeri") -filter:retweets since:<date>` if `id` is in `languages`

### Threads (at most 2)

1. `fully funded scholarship`
2. `beasiswa S2 luar negeri` if `id` is in `languages`, else `fellowship applications open`

## After a post is kept

Most posts are reposts of a program that has an official page. When the post names one:
- If it is already in the store or `programs.csv`, skip the post (the official row wins).
- Otherwise save the post as its row (`url` = permalink), and put the official link in `apply_url` when the post has it. Mention new programs in the summary and offer to add them to `programs.csv`; do not add them yourself.
