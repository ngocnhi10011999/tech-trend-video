# /video - Script and Storyboard for One Item

Produce a ready-to-record package for a 60–90 second vertical video in Vietnamese: `summary.md`, `script.md`, `storyboard.md`, `post.md`, `captions.srt`. Formats are in `.claude/skills/trend-video/video-format.md`; follow them exactly. Follow these steps in order.

## Step 0: Resolve and load

Resolve the item as in `/digest` Step 0. Read once: `channel-profile.md`, `voice.md`, `video-format.md`, `trust-boundary.md` (all in `.claude/skills/trend-video/`). Note the runtime range, pace (WPS), on-screen limits, CTA and base hashtags (defaults in parentheses if placeholders remain).

## Step 1: Fact base

If `content/<dir>/summary.md` does not exist, run the whole `/digest` workflow first. Then read `summary.md`; it is the **only** source of facts for every later step.

## Step 2: Pick the angle

State in two lines, before drafting: the one idea the viewer should leave with, and the hook (the most surprising true thing in the summary, or the viewer's problem it solves). If the summary has nothing surprising, say so and suggest a weaker angle or a different item.

## Step 3: Draft

Write `script.md`, `storyboard.md` and `post.md` into the folder.
- Script: `HOOK` within 3 s, then 3–5 beats, then `CTA`. Aim for the middle of the runtime range. Size each segment's narration to its length at the profile's pace (about WPS × seconds syllables). Voice per `voice.md`.
- Every number, name and claim must come from `summary.md`. Self-reported claims keep their attribution ("theo README…").
- Storyboard: one row per segment, same times. On-screen text is the key word or number, not the narration. Visuals the creator can capture.
- Post: caption, hashtags (base + specific), pinned comment with the source link.

## Step 4: Review

Dispatch one `script-reviewer` agent (`.claude/agents/script-reviewer.md`). Pass inline: the full `summary.md`, the three drafts, `voice.md`, and the profile's audience and format lines. It returns a verdict table and concrete edits.

## Step 5: Revise

Apply every edit that fixes a fact, attribution or clarity problem. For style suggestions, apply the ones consistent with `voice.md`. Never add a fact that is not in `summary.md`; if the reviewer found a better fact, add it to `summary.md` only with a source you read yourself.

## Step 6: Verify (mandatory)

```bash
python3 tools/verify_script.py check content/<dir> --wps <WPS> --min <RUNTIME_MIN> --max <RUNTIME_MAX> --line-chars <ONSCREEN_CHARS> --lines <ONSCREEN_LINES>
```

Fix every FAIL and rerun until it passes. Then build subtitles from the final script:

```bash
python3 tools/verify_script.py srt content/<dir>
```

## Step 7: Record and present

```bash
python3 tools/trend_state.py status <key> scripted
```

Present:
1. The angle and hook.
2. The script as a table (time, label, narration) and the storyboard.
3. The caption and hashtags.
4. The verify result (n/n passed) and the reviewer's fact-check verdict.
5. A recording checklist: the screenshots and screen recordings the storyboard needs, with exact URLs or commands.
