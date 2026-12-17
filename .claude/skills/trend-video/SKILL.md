---
name: trend-video
description: >
  Shared rules for turning trending technical content (GitHub repos, public LinkedIn posts)
  into Vietnamese short-video packages. Loaded by /trends, /rank, /digest and /video.
  Triggers on: trending repo, tech trend, video script, storyboard, content idea, /video
allowed-tools: Read, Glob, Grep
---

# Trend → video rules

Which file each command reads:

| File | /setup | /trends | /rank | /digest | /video |
|---|---|---|---|---|---|
| `channel-profile.md` – niche, audience, sources, format numbers | writes | ✓ | ✓ | | ✓ |
| `voice.md` – how narration sounds in Vietnamese | writes | | | | ✓ |
| `scoring.md` – the /rank rubric | | | ✓ | | |
| `video-format.md` – the exact file formats of a package | | | | ✓ | ✓ |
| `trust-boundary.md` – handling fetched and pasted content | | ✓ | ✓ | ✓ | ✓ |

If `channel-profile.md` still contains `[PLACEHOLDER]` values, tell the user to run `/setup` first, then continue with the defaults written next to each placeholder.
