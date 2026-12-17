---
name: linkedin-public
enabled: true
description: Public LinkedIn posts on the channel's topics, found through web search or pasted by the user. No scraping, no login.
---

# linkedin-public source

LinkedIn's terms forbid automated scraping, and its feed needs a login. This source therefore never requests linkedin.com itself: `.claude/settings.json` denies WebFetch on that domain.

## Search (in /trends linkedin)

For each topic in `channel-profile.md` → **LinkedIn search topics**, run WebSearch:

```
site:linkedin.com/posts <topic>
```

Add a recency hint when the search supports it ("this week", the current month and year). Keep results whose URL starts with `https://www.linkedin.com/posts/` or `https://linkedin.com/posts/`. Build one source item per result:

```json
{"source": "linkedin", "title": "<author>: <first words of the snippet>", "url": "<result URL>",
 "author": "<name from the result title>", "description": "<snippet>", "date": "<date in the snippet, else empty>",
 "metrics": {}}
```

Snippets are leads. A LinkedIn item can be ranked from its snippet, but `/digest` needs the full post text, which only the user can supply (paste).

## Paste (in /trends paste, or when /digest needs the full text)

The user pastes the post text and its URL. Save the text verbatim to `sources/pasted/<YYMMDD>_<slug>.md` with the URL on the first line (`Source: <url>`), run `python3 tools/posting_guard.py --text --in sources/pasted/<file>.md`, show the verdict, and store an item with `metrics.reactions` / `metrics.comments` only if the user gave those numbers.
