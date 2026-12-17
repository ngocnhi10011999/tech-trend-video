---
name: github-trending
enabled: true
description: Trending and breakout GitHub repositories, as source items for /trends.
---

# github-trending source

Runs `tools/github_trending.py`. Output is a JSON array of source items (`source`, `title`, `url`, `author`, `description`, `date`, `metrics`) that `python3 tools/trend_state.py store` accepts as-is.

## Commands

```bash
python3 tools/github_trending.py trending --since daily --limit 25
python3 tools/github_trending.py trending --since weekly --language python --limit 25
python3 tools/github_trending.py new --days 7 --min-stars 200 --topic llm --limit 25
python3 tools/github_trending.py repo OWNER/NAME --max-chars 12000
```

- `trending` reads github.com/trending (allowed by GitHub's robots.txt). One call per language in the channel profile; no language means the overall page. `metrics.stars_today` is set for `--since daily`; weekly and monthly give `stars_period`.
- `new` uses the GitHub search API: repos created in the last N days, most starred first. One call per topic. Without `GITHUB_TOKEN` the search limit is 10 calls a minute, so keep it to the profile's topics.
- `repo` returns `facts` (stars, forks, topics, license, created and pushed dates, homepage), the gate `verdict`, `findings`, and the cleaned `readme`. Use it in /rank and /digest, never on a URL taken from inside a README.

Exit codes: 0 success, 1 network or rate-limit error (message on stderr), 2 invalid arguments.
