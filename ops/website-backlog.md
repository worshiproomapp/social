# Website maintenance backlog (found by the social operation; never fixed from here)

The social operation reads the site's guides and printables and sometimes finds an error. It records the finding here and
leaves the website alone: website changes belong to the site's own repository and its owner. Each entry stays open until
someone checks it against its verification criteria; then it moves to "Closed" with the date and the evidence.

## Open

### WB-1 Printable reading plan: "Each day has two readings" (found 2026-12-15)

- Page: https://worshiproom.com/guides/printable-bible-reading-plan (text mirrored in
  `content/guides-text/printable-bible-reading-plan.txt`, line 10).
- Claim on the page: "Each day has two readings: an Old Testament reading ... and a New Testament reading or psalm".
- Evidence: the 365-day plan itself (parsed from the guide into `content/plans.json` and checked: all 1,189 chapters, each
  read exactly once) has three readings on 32 days. On those days a psalm is added beside the New Testament reading: days 5,
  21, 29, 45, 53, 69, 78, 94, 102, 118, 126, 142, 151, 167, 175, 191, 199, 215, 224, 240, 248, 256, 264, 272, 288, 297, 305,
  313, 321, 337, 345 and 361 (for example, day 5: Genesis 10–11, Psalm 2, Matthew 4). The plan is correct; only the
  sentence describing it is not.
- Recommended correction (one sentence, the plan unchanged): "Most days have two readings: an Old Testament reading ... and
  a New Testament reading or psalm. On 32 days a short psalm is added as a third reading."
- Verify when fixed: (1) the live page no longer says every day has two readings; (2) the printable PDF's day rows are
  unchanged (day 5 still lists Psalm 2 and Matthew 4); (3) refresh `content/guides-text/printable-bible-reading-plan.txt`
  and run `python3 tools/lamplight/plans.py --check` (it must still find 365 days, 1,189 chapters, 32 three-reading days).
- Social impact meanwhile: none of our posts repeat the "two readings" sentence. `tools/lamplight/sources.py` accepts plan
  facts only when recomputed from `content/plans.json`, so a post can't inherit the error.

## Closed

(none yet)
