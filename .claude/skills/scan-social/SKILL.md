---
name: scan-social
description: Find job leads in social posts on LinkedIn, X and Threads through the user's own logged-in Chrome. Searches for hiring posts by recruiters, HR and people working remote or abroad, drops seekers, bait and scams, and adds real leads to data/jobs.csv. Use when the user says "scan LinkedIn", "check social posts for jobs", "find hiring posts", or when /job-hunt runs.
---

# scan-social

Reads `profile.md`, searches each platform for hiring posts in the user's own Chrome (Claude in Chrome), classifies every post, and appends the leads to `data/jobs.csv` through `scripts/jobs.py`. Read-only: it never likes, comments, follows, connects, messages or applies.

Args: `linkedin`, `x`, `threads`, or `all` (default: every social source listed in `profile.md`), plus `--since 24h|week`. Platforms run one after another in the same tab.

Run commands from the project root.

## Before anything

1. If `profile.md` is missing, stop and tell the user to run `/job-hunt setup`.
2. Load the Claude in Chrome tools in one ToolSearch call (`tabs_context_mcp`, `tabs_create_mcp`, `navigate`, `javascript_tool`, `computer`, `tabs_close_mcp`), call `tabs_context_mcp`, and open a new tab for the scan. If Chrome or the extension isn't connected, say so and stop: there is no fallback for social sources.
3. Read `references/classify.md` and `references/phrases.md`, plus each platform's file: `references/linkedin.md`, `references/x.md`, `references/threads.md`.
4. A platform that shows a login page is skipped, not failed: tell the user to sign in to it in Chrome, and carry on with the others.

## Scan a platform

Follow the platform file: build its queries from the profile, and for each one load the search, run the platform's page script (`scripts/<platform>.js`), extract posts, classify them, get the permalink of each kept post (LinkedIn: `copyLink`; X and Threads: already in `url`), wait a few seconds, move on.

The same opening often appears on several platforms. Within one run keep one row per company + role, preferring the post with an apply link.

Pace: one query at a time, 2 scroll loads per query, 3–5 seconds between queries, at most one full scan per platform per half day. If a search shows a login form, security check, CAPTCHA or "unusual activity" notice, stop that platform and tell the user. Never try to get past it.

## Save

Collect all kept rows (fields in `classify.md`) and save them in one call:

```bash
python3 scripts/jobs.py add <<'EOF'
{"url": "https://lnkd.in/p/abc123", "source": "linkedin", "label": "insider_referral", "author": "jane-doe-123", "author_title": "Senior iOS Engineer @ Acme, Amsterdam", "company": "Acme", "role": "iOS Engineer", "seniority": "mid", "location": "Amsterdam", "remote": "onsite", "visa_reloc": "visa+relocation", "apply_via": "DM", "apply_url": "", "posted_at": "2026-12-02"}
EOF
```

The store drops posts it has already seen.

## Finish

1. Close the tab you opened.
2. Summarise: queries run, posts read, kept per label, new rows saved (the store's count), scams spotted (one line each, no links).
3. Companies named in kept `hr_post` / `insider_referral` rows that aren't in `companies.csv`: list them and offer to add them with `/scan-careers add <name>`. Do not add them yourself.

Do not score here; `/job-hunt` scores everything.
