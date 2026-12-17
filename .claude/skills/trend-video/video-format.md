# /video package format

A package lives in `content/<YYMMDD>_<slug>/`, where `<slug>` is the repo name or a short kebab-case title. `tools/verify_script.py` parses these formats exactly; keep them.

## summary.md (written by /digest)

```markdown
# <title> — tóm tắt

## Là gì
Two or three sentences: what it is, in plain words.

## Vì sao đang hot
Bullets with the evidence: star counts and gains, dates, who posted it, the event behind it.

## Con số chính
| Chỉ số | Giá trị | Nguồn |
|---|---|---|
| Stars | 12,400 | GitHub API |

## Điểm đáng chú ý
Bullets: features, how it works, how to try it (install command if it is one line).

## Hạn chế / lưu ý
Bullets: self-reported benchmarks, license limits, maturity, anything a viewer should know.

## Dành cho ai
One or two sentences.

## Sources
- https://… (every page actually read)
```

Every number the script may use must be in this file. Write numbers with digits.

## script.md

One segment per line, `[MM:SS-MM:SS] LABEL: narration`. Segments are contiguous from 00:00. The first label is `HOOK` and ends by 00:03; the last is `CTA`. Typical beats: `HOOK`, `WHAT`, `WHY`, `HOW` or `DEMO`, `WHO`, `CTA` (labels are free uppercase words in between).

```markdown
# <title>

[00:00-00:03] HOOK: …
[00:03-00:15] WHAT: …
[01:00-01:08] CTA: …
```

Pace: at most `WPS × 1.25` syllables per second in any segment; overall narration fills at least 70% of the runtime.

## storyboard.md

A table with one row per script segment, same times, same order:

```markdown
| # | Time | On-screen text | Visual |
|---|---|---|---|
| 1 | 00:00-00:03 | Nhanh gấp 8x pandas? | Zoom vào biểu đồ benchmark trong README |
```

- **On-screen text:** at most 2 lines of 32 characters; break lines with `<br>`; `—` for none.
- **Visual:** something the creator can actually capture: repo page screenshot, README image, terminal demo with the exact command, the creator on camera, a simple diagram, B-roll idea. Never a visual that implies a fact not in the summary.

## post.md

```markdown
# Post — <title>

## Caption
1–3 short sentences, ≤ 2200 characters, ends with where to find the link.

## Hashtags
3–8 hashtags: base hashtags from the channel profile plus 1–4 specific ones.

## Pinned comment
The source link(s) and one line of context.
```

## captions.srt

Never written by hand: `python3 tools/verify_script.py srt <dir>` builds it from the final script.
