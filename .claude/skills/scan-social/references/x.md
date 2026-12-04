# X (Twitter)

Requires the user to be signed in to x.com in Chrome. Signed out, search redirects to a login page: stop and ask the user to sign in themselves. Never type credentials.

## Search URL

```
https://x.com/search?q=<url-encoded query>&src=typed_query
```

- Default tab is Top (relevance). Add `&f=live` for Latest only if Top returns too few posts.
- Operators: several `( … OR … )` groups are fine, `"exact phrase"`, `-filter:retweets`, `-filter:replies`, `since:YYYY-MM-DD`, `lang:en` / `lang:id`, `min_faves:3` (cuts bot spam).
- Always add `-filter:retweets since:<date>` with the date 1 day back for daily runs, 7 days back on a first run or after a gap.

## Building queries (at most 4 per run)

Role words come from the first two `role_priority` groups in `profile.md`, phrases from `phrases.md`. On X use role **phrases**, not single words: `swift` alone matches "SWIFT. QUALITY" and sports teams, and `iOS` alone matches app launches. Use `"iOS engineer" OR "iOS developer"`, `"mobile engineer" OR "android developer" OR "flutter developer"`.

1. `(hiring OR "DM me") (<tier 1 phrases>) (remote OR relocation OR "visa sponsorship") -filter:retweets since:<date>`. This was the only productive X query in the Dec 2026 test.
2. `("we're hiring" OR "my team is hiring" OR "join my team") (<tier 1 phrases>) -filter:retweets since:<date>`
3. `(hiring OR "we're hiring") (<tier 2 phrases>) (remote OR relocation) -filter:retweets min_faves:2 since:<date>`
4. local: `(hiring OR lowongan) (<tier 1 + tier 2 phrases>) (<local cities>) -filter:retweets since:<date>`, only if `want.local` is set

Bahasa queries on X (`lowongan`, `loker`) returned only "job receh" micro-task spam for iPhone owners in the test. Skip them on X; LinkedIn covers Indonesian roles far better.

## Page flow

1. Navigate the tab to the search URL.
2. Read `scripts/x.js` and run it with `javascript_tool` (returns `'ready'`). Re-run after every navigation.
3. `await __jc.load(2)` then `await __jc.extract()`. Each post already has its permalink `url` and an exact `posted_at`. X unmounts posts that scroll far off-screen, so extract right after loading.
4. Classify (see `classify.md`). `author` = the `@handle`; `author_title` = the display name (X shows no headline in search).
5. A post ending in "Show more" is cut off. If it looks like a keeper but key facts (location, company) are missing, open its `url` in the same tab, read it with `get_page_text`, then go back to the search. At most 3 per query.
6. Wait 3–5 seconds before the next query.

### When the script can't run

Some pages refuse `javascript_tool` with "Cannot access a chrome-extension:// URL of different extension" (another Chrome extension's frame on the page). Don't retry more than once. Read the page without scripts instead:

1. `get_page_text`: posts in order as `name / @handle / age / text / counts`.
2. `read_page` with `filter: "interactive"`: each post's date link, e.g. `link "Nov 30" href="/handle/status/<id>"`. That href is the permalink (prefix `https://x.com`).
3. Match text to permalink by handle and order. Scroll with `computer` action `scroll` and repeat once for more posts.

## Stop conditions

Login page, "Something went wrong. Try reloading" twice in a row, rate-limit notice, or any verification challenge: stop X and tell the user.

## Never click

Like, Repost, Reply, Bookmark, Share, Follow, Subscribe, or anything in a post's "More" menu.
