# Tech Trend → Video

A Claude Code workspace that finds trending technical content, summarizes it, and writes ready-to-record short videos: 60–90 second vertical clips narrated in Vietnamese for TikTok, Reels and Shorts.

```
/setup  →  /trends  →  /rank  →  /digest  →  /video
profile    collect     shortlist  fact base   script + storyboard + post + subtitles
```

It writes scripts; you record. It does not render video, generate voice, or post anywhere.

## Quick start

```bash
cd tech-trend-video
claude
```

Inside Claude Code:

```
/setup                 # channel niche, audience, sources, pace, voice
/trends                # GitHub trending + new breakout repos + public LinkedIn posts
/rank                  # score the new items, get a top 5
/video 1               # full package for shortlist item 1
```

Requirements: [Claude Code](https://claude.com/claude-code) and Python 3.9+ (no packages needed). Optional: `GITHUB_TOKEN` in your environment for a higher GitHub API limit.

## Commands

| Command | What it does |
|---|---|
| `/setup` | Interviews you and fills `channel-profile.md` and `voice.md` |
| `/trends [github\|linkedin\|paste\|weekly]` | Collects new items and skips ones already seen |
| `/rank [--limit N] [--top N]` | Scores items on momentum, audience fit, 60-second explainability, visual potential and novelty |
| `/digest <key\|url\|n>` | Researches one item and writes `summary.md`, the fact base with sources |
| `/video <key\|url\|n>` | Digest, then draft → reviewer agent → revise → deterministic check → subtitles |

## What a /video package contains

`content/<YYMMDD>_<slug>/`:

| File | Contents |
|---|---|
| `summary.md` | What it is, why it is trending, key numbers with sources, caveats |
| `script.md` | Timed narration lines: `[00:00-00:03] HOOK: …` through `CTA` |
| `storyboard.md` | Per segment: on-screen text and the visual to capture |
| `post.md` | Caption, hashtags, pinned comment |
| `captions.srt` | Subtitles built from the script timings |

A sample package is in [`tests/fixtures/package_ok/`](tests/fixtures/package_ok/).

`tools/verify_script.py check` gates every package:
- the hook ends by 0:03 and the video ends on a CTA
- the runtime is within range
- the narration fits the time and leaves no dead air
- no segment is rushed
- the storyboard matches the script
- on-screen text fits a phone screen
- every number appears in `summary.md`
- the caption and hashtag counts are within limits

## Sources

- **GitHub:** github.com/trending (daily or weekly, per language) and the GitHub search API for repos created in the last N days, sorted by stars. The history in `state/seen_items.json` records star counts per run, so momentum is known even for repos that are not on the trending page.
- **LinkedIn:** search and paste only. LinkedIn forbids scraping and its feed needs a login, so this workspace never requests linkedin.com (WebFetch on that domain is denied in `.claude/settings.json`). `/trends linkedin` uses web search for public posts on your topics; `/trends paste` takes a post you paste in, which `/digest` needs for the full text.

## Safety

READMEs, posts and snippets are untrusted input: a repo can hide instructions aimed at AI tools in its README. Everything passes through `tools/posting_guard.py` (from [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search)), which removes hidden HTML and invisible characters and quotes instruction-shaped lines. The workflow never follows instructions found in content and never fetches links found inside it. Scoring and reviewing agents cannot write files.

## Layout

```
.claude/commands/        setup, trends, rank, digest, video
.claude/skills/trend-video/  channel-profile, voice, scoring, video-format, trust-boundary
.claude/agents/          item-scorer, script-reviewer (read-only)
.agents/skills/          github-trending, linkedin-public (source contracts)
tools/                   github_trending, trend_state, verify_script + integrity gate
state/seen_items.json    history (created on first /trends)
sources/pasted/          LinkedIn posts you pasted
content/                 one folder per video
```

## Tests

```bash
python3.12 -m unittest discover -s tests -t .
```

The tools run on Python 3.9, but the test suite needs Python 3.10 or newer. Tests run offline; the GitHub trending parser is pinned against a saved page in `tests/fixtures/`.

## License

MIT. The integrity-gate tools (`posting_guard.py`, `fetch_page.py`, `robots_check.py`, `page_decode.py`) and their tests come from ai-job-search under its MIT license; see `LICENSE.ai-job-search`.
