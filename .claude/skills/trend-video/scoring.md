# /rank scoring rubric

Score each item 0–100 as the weighted sum of five dimensions, each rated 0–10. Rate from the item's stored fields, the fetched README or post, and `channel-profile.md`; no outside research at this stage.

| Dimension | Weight | 10 means | 0 means |
|---|---|---|---|
| **Momentum** | 2.5 | Hundreds of stars a day, or a post with unusual engagement for its topic | Flat or unknown |
| **Audience fit** | 2.5 | Squarely in the niche and level of the channel profile | Outside the niche |
| **Explainable in 60 s** | 2.0 | One clear idea a viewer gets on first hearing | Needs deep background |
| **Visual potential** | 1.5 | A demo, UI, before/after or benchmark chart to show on screen | Only text to show |
| **Novelty** | 1.5 | New this week, or a surprising angle on something known | Already widely covered |

Score = sum of (rating × weight). Round to one decimal.

## Vetoes (set `"skip": true`, score as computed)
- The item matches **Always skip** in `channel-profile.md`.
- The README or post is empty, or the gate verdict starts with ⚠ and the flagged content is the main content.
- The repo is archived, or it is an awesome-list or link dump with nothing to demonstrate (score at most 40 even when not skipped, unless the niche is lists).
- The claim that makes it interesting cannot be checked from the README, the repo facts or a reputable source.

## Notes
For every scored item write one `notes` line in Vietnamese or English: the angle for the video ("Thay pandas khi đọc CSV lớn, có benchmark 8x") and the main risk ("benchmark tự công bố").
