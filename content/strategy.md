# Worship Room social strategy

Owner of this file: the weekly pack task (it reads it before writing a pack; its first-Wednesday monthly review updates it)
and the twice-monthly health check. "What we know" changes only on an analyzer finding that has been replicated. Last full review: 2026-12-07.

## What governs the automated runs now (updated 2026-12-17; newest decision wins)

When an older paragraph, report or proposal disagrees with this list, this list wins. Dated reports in `content/reports/`
and the private redesign report are history, not instructions.

1. Brand, Scripture and cadence rules in `CLAUDE.md` (cadence approved 2026-12-07: 5 TikTok / 4 Instagram Reels / 5 Pinterest
   per ISO week, ceilings, five-day review window measured from when previews are live, queue cap 10).
2. Current look is the default everywhere (payoff-first videos, galaxy image pins). Owner's decision 2026-12-15: The Room
   (`lamplight-2`) runs only as the challenger arm of the registered tests `pin-paper` (earliest W53, built Dec 23),
   `ig-identity` (item 4) and `tt-room` (earliest W03, only if
   `tt-system` formally closed). Anything beyond those tests is a separate owner decision.
3. Running tests: `tt-system` (TikTok) and `ig-render` (Instagram); rules in `content/experiments.json`. One running test per
   channel. A video-pin capability probe is planned for W02 (roadmap 2a).
4. AI imagery stays out of every live post except owner-approved Worship Room paintings (AP-2026-12-15), used only in a
   running experiment's illustrated arm under `content/illustrated.md`. Owner's decision 2026-12-21: `ig-identity`, one
   head-to-head of The Room and the illustrated collection on Instagram, 2 + 2 Reels a week for four weeks from W01 (built
   Dec 30, posts Jan 5-30), replaces `ig-room` and `ig-painted`. It gives up a same-week comparison with the old look to put
   the new identity in public sooner; past galaxy Reels are context only. In those weeks the galaxy look is an emergency
   fallback on Instagram, not a regular slot. Then (same day): `ig-rotation` keeps 2 + 2 a week from Feb 1 until the evidence
   supports a decision, recorded apart from `ig-identity`; the galaxy look is retired from regular Instagram publishing for good
   (fallback only, from Jan 4); improvement is continuous (`content/improvement.md`). TikTok and Pinterest stay on their current plans until their own tests close.
5. Duplicate safety (2026-12-15): a post is identified by recorded id, media file or unique full caption; an earlier write
   whose identity is uncertain is never repeated automatically (`tools/reconcile.py`, `CLAUDE.md` step 8).
6. Open investigations that do not change the plan by themselves: Pinterest distribution (`ops/pinterest-distribution.md`)
   and the website backlog (`ops/website-backlog.md`; the website is never changed from here).

## The job of social before launch

Worship Room opens mid-2027. Until then every post has one of three purposes, and the pack names it on each post (`purpose`):

| Purpose | What success looks like | Primary metric (with its denominator) |
|---|---|---|
| `discover` | New people see it and watch or read to the end | TikTok/IG: average watch % of length, reach; Pinterest: impressions |
| `save` | People keep it for a hard day | saves per 100 reach (per 1,000 impressions on Pinterest) |
| `visit` | People go to the guide, then join the list | Pinterest outbound clicks; site visits and signups by guide path |

## The funnel and where each step is measured

| Step | Measured by | Available today? |
|---|---|---|
| Impression / reach | Buffer metrics per post | Yes |
| Engagement (watch time, saves, shares, comments) | Buffer metrics per post | Yes. No retention curve. |
| Profile visit / link-in-bio tap | TikTok and Instagram native analytics | Owner only; not in Buffer |
| Outbound click | Pinterest native analytics | Owner only; Buffer "Pin Clicks" are closeups, not link clicks |
| Website visit | Cloudflare Web Analytics on worshiproom.com (path, referrer host, country) | Yes, owner dashboard. It does not log query strings, so it never sees UTM labels (official FAQ, checked 2026-11-19). |
| Guide engagement | Same, by guide path | Yes, page views only |
| Waitlist signup | D1 `subscribers.source` = `coming-soon:<path>` | Yes, by page. Not by platform or post. |

The gap: nothing today connects a signup to the platform or post that sent the person. The fix is drafted, not deployed
(see "Website attribution" below).

## Tracked links (UTM)

Every clickable destination carries:

```
utm_source=<tiktok|instagram|pinterest>&utm_medium=social&utm_campaign=<YYYY-MM>-pack&utm_content=<post id>&utm_term=<guide slug>
```

- Post ids are `<YYYY-MM>-<tt|ig|pin>-<nn>` and are unique within a pack. `tools/build.py` writes the tracked link per post.
- Pinterest pins use the tracked link as the pin URL (every pin is clickable).
- TikTok and Instagram captions are not clickable, so captions keep the clean path (worshiproom.com/guides/...). Tracking those
  platforms happens through the bio link.
- Bio links (owner sets these once):
  - Instagram: `https://worshiproom.com/?utm_source=instagram&utm_medium=social&utm_campaign=profile&utm_content=bio`
  - TikTok (if the profile link field is available): `https://worshiproom.com/?utm_source=tiktok&utm_medium=social&utm_campaign=profile&utm_content=bio`
  - Pinterest profile website: `https://worshiproom.com/?utm_source=pinterest&utm_medium=social&utm_campaign=profile&utm_content=bio`
- Until the website attribution patch ships, UTMs are recorded nowhere; they are harmless, and they start counting the day it ships.

### What can actually be attributed

| Platform | Click path | Finest attribution we can measure |
|---|---|---|
| Pinterest | every pin links to its guide with its own tracked link | the individual pin (post id), its guide, landing page and signup page |
| Instagram | captions aren't clickable; the bio link is shared by every post | the platform only (`utm_content=bio`) |
| TikTok | same, and the bio link field may not be available yet | the platform only, once a bio link exists |

Post-level performance on Instagram and TikTok comes from in-app metrics (reach, watch time, saves, shares), not from site visits
or signups. Never report an Instagram or TikTok signup as coming from a specific post.
Possible upgrade (needs the owner's approval; a one-time website change): a `worshiproom.com/links` page as the bio link, with one
tile per guide topic, each carrying `utm_content=bio-<guide slug>`, and captions that end "Link in bio: <guide name>". That
measures which topic sent the person (self-selected by the tile they tap), not which post.

## Website attribution (approved in principle 2026-12-07; waiting on the owner's deploy)

`proposals/site-attribution/` (a copy also sits in `~/worshiproom-coming-soon/proposals/attribution/`, byte-identical):
cookieless first-touch capture of the UTM fields in sessionStorage, stored with the signup in new nullable D1 columns, an
aggregate daily landing count, and the privacy-policy sentence that ships with it. Revalidated 2026-12-07 against the live
Worker (same code as `~/worshiproom-coming-soon/src/worker.js`), the live D1 schema (only migration 0001 applied, 3 rows)
and the current site files: the patch applies cleanly, the migration is additive and backward compatible (old code still
inserts), and the end-to-end test passed 12/12. Deploy steps: `proposals/site-attribution/DEPLOY.md`. Until it is live,
platform-level traffic comes from Cloudflare's referrer report and guide-level signups from D1 `source`.

## Cadence and formats (approved 2026-12-07; numbers in `content/cadence.json`)

TikTok 5, Instagram 4, Pinterest 5 per week, each a ceiling (quality first). Why (Dec 7 audit, `content/reports/` and the
audit doc): every TikTok got its own ~90–140 view test regardless of volume, so each TikTok post is an independent sample
(Buffer's 11.4M-post study: steepest per-post gain at 2–5 a week); Instagram feed posts reached 1–2 people with no
followers while Reels reach non-followers, so Instagram runs 4 Reels; Pinterest wants fresh pins weekly.

**TikTok:** payoff-first videos (verse readable on frame 0, 8–12 s, loops); 1 current-system video a week while
`tt-system` runs. Photo carousels paused (`tt-format` paused).

**Instagram:** Reels only, each an Instagram render with its own headline (never the TikTok file). Feed images and
carousels are PAUSED, not abandoned: revisit when the account has 300+ followers, or two consecutive Reels reach 500+
people, or on 2027-03-01, with an `ig-carousel-revisit` test (cadence.json).

**Pinterest:** fresh image pins; video pins after one is proven to publish through the Buffer MCP (then `pin-video`).
Through January weight toward Bible in a year, printable plans and where to start (the printable-plan pin, a pin created natively on
Pinterest on Nov 10, held 163 of all 441 pin impressions (27 pins) at 34 days, measured Dec 14, and 5 of the 9 pin clicks; it was 119 of 359 on Dec 7).
(Corrected 2026-12-17: the "409" written on Dec 14 cannot be reproduced from the preserved Dec 14 snapshot, which gives 416 for the 18 native
November pins, 440 for all November pins and 441 for all 27; 441 is the figure to use.) Buffer's Pinterest "clicks" are Pin clicks (closeups), not site visits: never report them as visits.

**YouTube** (channel created 2026-12-03: "Worship Room App", @worshiproomapp; YouTube rejected the name "Worship Room").
Profile, links and banner are set (banner source: `assets/brand/`). No posting yet: Buffer Free is full at 3 channels. When the
owner upgrades Buffer before launch and connects YouTube, every TikTok video also goes out as a YouTube Short (same weekly
pack, YouTube's own title and description, tracked link `utm_source=youtube` in the description).

**Backlog:** five prayer pins (healing, how to pray, strength, grief, guidance) were scheduled in Chrome before Buffer and never
published. Their topics go to the front of the Pinterest queue, re-rendered in the current look.

## Content pillars (every post fits one)

1. **Prayers for a moment** (anxiety, can't sleep, grief, strength, guidance, healing, morning). Short, humble prayers in our own words.
2. **Scripture with context** (Psalm 23, Psalm 91, Jeremiah 29:11, Philippians 4:6-7). The verse, plus one sentence of context taken from our guide.
3. **Real questions, plain answers** ("Is it a sin to feel anxious?", "Where should I start reading the Bible?"). Answers come from the
   guide text; `build.py` fails a carousel slide or answer page whose sentences are not in the linked guide.
4. **Bible reading help** (in a year, where to start, the printable plan). The printable plan is the best Pinterest performer so far (163 impressions at 34 days, measured 2026-12-14; the older "26" was
   its count at about 9 days on 2026-11-19). Still one pin: an observation, not a finding.

## Experiments

The registry is `content/experiments.json` (one RUNNING experiment per channel; the build enforces it). Rules: 4+ posts and
300+ reach per arm and a 1.5x gap make a PRELIMINARY finding; it is adopted only when a replication (a second, later set)
agrees. Video comparisons use several measures together (average watch seconds, watched % of length, reach, likes and
shares per reach): watched % is not a completion rate, and shorter videos raise it mechanically, so it never decides alone.
`tt-system` compares two creative systems (several variables at once); a win says which system, not why; follow-up tests
isolate one variable each (opening frame, length, end card, loop).

Running: `tt-system` (TikTok), `ig-render` (Instagram). Planned: `pin-video` (after the first video pin is proven),
`sendable` (Instagram, after `ig-render`). Paused: `tt-format`, `comment-prompt`. Retired: `tt-pace`, `ig-feed-format`.

## Roadmap and gates (the weekly run advances these on its own when a gate is met; log each step in ops/implementation-log.md)

| Phase | Work | Gate to start | Gate to finish |
|---|---|---|---|
| 1 Basics | cadence 5/4/5, payoff-first, Instagram renders, reserve, safeguards, ledger | done 2026-12-07 | two weekly packs ship with no gap and no duplicates |
| 2a Video-pin capability test | ONE payoff pin video (`pin` render) in a W02 slot (built 2027-01-06), on a guide not pinned in 14 days. It is a capability probe, not part of `pin-paper`: it takes one of the week's five pin slots and belongs to neither image arm. Moved from W53 (2026-12-17, owner's decision on The Room): W53 and W01 carry the `pin-paper` cohorts. Phase 1 must still be finished (two consecutive weekly packs, W51 and W52, fully scheduled, every item matched by `tools/reconcile.py`, no duplicates, `tools/coverage.py` at target or with a recorded `short`). Record connector acceptance, publication and positive impressions as three separate results; a pending or ambiguous create is reconciled before any retry; an eligible image pin is the fallback | Phase 1 finished and the W02 build | it shows `sent` with no error and impressions > 0 within 7 days; then `pin-video` may run after `pin-paper` concludes. If it errors, log why and keep image pins |
| 2b January reading season | Bible in a year / printable plan / where to start weighted on Pinterest Dec 21 – Jan 17; the TikTok reading-plan lab trial is ON HOLD (2026-12-14): a one-post-a-week labeled trial has no control and cannot produce evidence (lab work stays inactive by default). The owner's creative decision came on 2026-12-15: new looks enter only through the registered tests in 2d. Pinterest topic weighting proceeds in the current look | Dec 16 pack (Pinterest weighting only) | through Jan 17 |
| 2c Next experiments | when `tt-system` has a preliminary result: replicate it (4 more per arm); then `tt-room` (2d), then a single-variable follow-up or `tt-format`. When `ig-render` closes: `ig-identity` (2e), then `ig-rotation` | analyzer output | replication agrees |
| 2d The Room, conditional tests (owner's decision 2026-12-15) | The Room (`lamplight-2`, `tools/lamplight/`, runbook `content/lamplight.md`) enters ONLY as the challenger arm of a registered experiment; the current approved look stays the default everywhere else. `pin-paper`: W53 (3 paper + 2 galaxy) and W01 (2 paper + 3 galaxy). On Instagram, The Room runs in `ig-identity` (2e). `tt-room`: earliest W03 (built Jan 13), only once `tt-system` has formally closed; nothing is pre-scheduled on TikTok. Each experiment's `starts_after`, cohorts, calculation, zero handling, review date, extension, replication and fallback are in `content/experiments.json`; the run that starts one sets `status: running` and `since`, and logs it. A permanent switch, a new channel, more posts or an account redesign are the owner's separate decisions | each experiment's `starts_after` | its replication or fallback |
| 2e Instagram identity (owner's decision 2026-12-21) | `ig-identity`: The Room vs the illustrated collection, two matched pairs a week, W01-W04. W01-W02 Reels are written (private store); W03-W04 have briefs. Weekly reports add a creative read, hypotheses only. At today's reach a formal winner is unlikely (see `expected_power`), so results inform the choice and never force one. `ig-rotation` continues 2 + 2 from W05, read in separate four-week blocks | `ig-render` closed, art store verified, whole pack passes (Dec 30 build) | `ig-identity` read 2027-02-03; `ig-rotation` block reads from 2027-03-03 |
| 3 Scale | apply replicated findings; Lent from Feb 10 and Easter Mar 28, 2027 with existing guides; lab formats one at a time as experiment arms | at least one replicated finding | spring |
| 4 Pre-launch | Buffer upgrade is the owner's decision (YouTube Shorts, first comments, larger queue); launch-week plan | owner approves the cost | launch |

## What we know (FINDINGS only)

None yet. Six test posts and 20 early pins are below every threshold. See `content/insights.md` for observations and hypotheses.

## Decision rules for the health check

- **Fix automatically:** a post in `error`, a media URL that fails, a broken or wrong link, a typo or rule break in a queued caption.
- **Never automatically:** move, rewrite, or delete a queued post because of weak or early numbers.
- **Strategy changes:** only on a FINDING, and they apply to the next pack (written into this file), not to the queue.
