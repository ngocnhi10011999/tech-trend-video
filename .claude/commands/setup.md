# /setup - Channel Profile

Fill in `.claude/skills/trend-video/channel-profile.md` and `voice.md` through a short interview. `$ARGUMENTS` may be `--section sources|format|voice` to redo one part.

## Step 1: Read

Read both files. List which `[PLACEHOLDER]` values are still unset.

## Step 2: Interview

Ask with AskUserQuestion, at most 4 questions per round, offering the current default as the first option:

1. **Channel:** name, platforms, niche, audience level.
2. **Sources:** GitHub languages to watch, GitHub topics for new-repo search, LinkedIn search topics, always-skip topics.
3. **Format:** runtime range, pace (offer 3.5 / 4.0 / 4.5 syllables per second; suggest the user reads one sample script aloud with a timer to calibrate), CTA, base hashtags.
4. **Voice:** pronouns (mình–bạn, tôi–các bạn, anh em…), tone, regional style. Ask for one or two sentences in their own speaking style, to use as the example lines.

Skip questions whose answers are already set unless the user asked for that section.

## Step 3: Write

Replace each answered placeholder, including its brackets and the parenthesized default, with the answer. Keep the file structure. Show a short diff summary.

## Step 4: Next

Suggest `/trends` to collect the first batch.
