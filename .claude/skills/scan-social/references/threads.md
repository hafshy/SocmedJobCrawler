# Threads

Requires the user to be signed in to threads.com in Chrome (it logs in through Instagram). Signed out, search shows "No results" behind a "Continue with Instagram" dialog: stop and ask the user to sign in themselves. Never type credentials.

Expect little from Threads for tech roles. In the Dec 2026 test, 3 queries (`hiring iOS`, `lowongan iOS developer`, `hiring iOS developer`) returned zero usable leads: content-creator gigs, US job-alert bots, and general Indonesian "loker" posts (therapists, camera operators). Keep it to 2 queries per run and stop early if the first is all noise.

## Search URL

```
https://www.threads.com/search?q=<url-encoded query>&serp_type=default&filter=recent
```

- `filter=recent` is the Recent tab (verified). Top mixes in old posts.
- No boolean operators, no date filter, and matching is loose: any one word can match ("lowongan iOS developer" returns any "lowongan" post). `exact_match=true` is dropped by a redirect.
- Check the age yourself and drop posts older than the run window (1 day daily, 7 days on a first run).

## Queries (at most 2 per run)

1. `<tier 1 word> developer hiring` (e.g. `iOS developer hiring`)
2. `<tier 1 word> <local city>` (e.g. `iOS Jakarta`) if `want.local` is set, else `<tier 2 word> developer hiring`

## Page flow

`javascript_tool` was refused on every Threads page tested ("Cannot access a chrome-extension:// URL of different extension"), so read without scripts. Try `scripts/threads.js` once; if refused, use this:

1. Navigate, then `computer` action `wait` 3 seconds (reading too early returns only the sidebar).
2. `get_page_text`: posts in order as `handle / age / text`. Ignore the "Follow suggestions" block at the end.
3. `find` with query `post` or `read_page` with `filter: "interactive"`: each post's link `href="/@handle/post/<code>"`. Prefix `https://www.threads.com` for the permalink.
4. Match text to permalink by handle and order.
5. Classify (see `classify.md`). `author` = the handle. Ages look like `1m`, `9h`, `2d`; convert as for LinkedIn.

## Stop conditions

Login dialog, "Something went wrong", rate-limit or checkpoint pages: stop Threads and tell the user.

## Never click

Like, Reply, Repost, Share, Follow, or anything in a post's "More" menu.
