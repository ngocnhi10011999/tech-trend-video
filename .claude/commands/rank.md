# /rank - Score New Items into a Shortlist

Score the items `/trends` collected with the rubric in `.claude/skills/trend-video/scoring.md` and return a shortlist. Triage only: `/digest` does the real research.

## Step 0: Parse input

`$ARGUMENTS`: `--limit N` items to score (default 10), `--top N` shortlist size (default 5), `--source github|linkedin`.

## Step 1: Load

```bash
python3 tools/trend_state.py list --status new --limit <N> [--source <s>]
```

If `total` is 0, say there is nothing new and suggest `/trends`. Read `channel-profile.md` and `scoring.md` once.

## Step 2: Fetch and score

Dispatch `item-scorer` agents (`.claude/agents/item-scorer.md`) with the Agent tool, about 5 items each, in parallel. Pass inline: the compact rows, the full text of `scoring.md`, and the profile's niche, audience, prefer and always-skip lines. Each agent returns a JSON array of `{"key", "score", "skip", "notes", "verdict"}`.

For a LinkedIn item the agent scores from the stored snippet only.

## Step 3: Save

Write the merged array to `<scratchpad>/scores.json`, then:

```bash
python3 tools/trend_state.py scores --in <scratchpad>/scores.json
```

Report any `rejected` keys.

## Step 4: Present

```bash
python3 tools/trend_state.py list --status ranked --limit <top>
```

Show the shortlist as a numbered table: score, title, momentum, the notes line (angle and risk), and the gate verdict if it was flagged. List skipped items in one line with their reason.

End with: "Pick a number for `/video`, or `/digest <key>` to research first."
