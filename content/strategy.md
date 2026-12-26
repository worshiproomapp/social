# Worship Room social strategy

Owner of this file: the weekly pack task (it reads it before writing a pack; its first-Wednesday monthly review updates it)
and the twice-monthly health check. "What we know" changes only on an analyzer finding that has been replicated. Last full review: 2026-12-07.

## What governs the automated runs now (updated 2026-12-25; newest decision wins)

When an older paragraph, report or proposal disagrees with this list, this list wins. Dated reports in `content/reports/`
and the private redesign report are history, not instructions.

1. Brand, Scripture and cadence rules in `CLAUDE.md` (cadence approved 2026-12-07: 5 TikTok / 4 Instagram Reels / 5 Pinterest
   per ISO week, ceilings, five-day review window measured from when previews are live, queue cap 10).
2. **Original paintings are the standard on every channel, permanently** (owner's decision 2026-12-25), in the Room, Immersive, Daily and
   Pinterest editorial layouts. The galaxy look and the drawn window scenes are retired with no exception; the build and the scheduler refuse
   them. A missing painting means another painting, then a painted backup, then an open slot flagged for the owner.
3. TikTok: `tt-story` (a story in two or three paintings against one painting, both 18 s) is planned for Jan 18 to Feb 14, two and two a week plus a
   regular Sunday post; it needs the owner's ear on the new music first. Purpose and asks: `content/engagement.md`. Measurement: `content/measurement.md`.
   Running test: `ig-layout` on Instagram from Jan 5 (Room vs Immersive, both painted, 2 + 2 a week in matched pairs, repeating four-week
   blocks, no forced winner). Pinterest has no running test; layouts outside tests rotate and are described, not judged. Closed or never
   started, with results kept in `content/experiments.json`: `tt-system`, `ig-render`, `pin-paper`, `ig-identity`, `ig-rotation`, `tt-room`.
4. Roles: the owner's ChatGPT creative director makes and directs the art and music; this operation composes, writes, animates, checks,
   schedules and measures. Approvals AP-2026-12-15 (49 paintings), AP-2026-12-25 (Crossing, Kingfisher, PlaceKept) and AP-2026-12-25b (nine
   expansion paintings and one companion; three more are held for repainting).
   New paintings and music need an approval entry in the register before use. No other AI imagery.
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

**TikTok:** painted 13 s films, rotating Room, Immersive and Daily. **Instagram:** Reels only, each composed for Instagram (never the TikTok
file, hook or caption). Feed images and carousels stay paused (revisit rule in cadence.json). **Pinterest:** painted editorial pins, each a complete
useful page linking to a different guide. Through January weight toward Bible in a year, printable plans and where to start (the
printable-plan pin made natively on Nov 10 held 163 of all 441 pin impressions at 34 days, measured Dec 14). Buffer's Pinterest "clicks" are
closeups, not site visits: never report them as visits.

**YouTube** (channel created 2026-12-03: "Worship Room App", @worshiproomapp; YouTube rejected the name "Worship Room").
Profile, links and banner are set (banner source: `assets/brand/`). No posting yet: Buffer Free is full at 3 channels. When the
owner upgrades Buffer before launch and connects YouTube, every TikTok video also goes out as a YouTube Short (same weekly
pack, YouTube's own title and description, tracked link `utm_source=youtube` in the description).

**Backlog:** five prayer pins (healing, how to pray, strength, grief, guidance) were scheduled in Chrome before Buffer and never
published. Their topics go to the front of the Pinterest queue.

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
Running: `ig-layout` (Instagram). Planned: `pin-video` (a painted film pin, after a capability probe the owner hears about first), `sendable`
(only if the owner chooses it instead). Paused: `tt-format`, `comment-prompt`. Everything else is retired with its result recorded.

**Baselines before the change** (read 2026-12-25, posts since Dec 1, all in the old looks): TikTok 15 posts, median reach 94, total 1,633,
11.3 engagements per 100 reached, median average watch 2.45 s. Instagram 13 Reels, median reach 7, total 252, 15.9 per 100, 3.84 s. Pinterest 16
pins, median 0.5 impressions, 90 in all, 73 of them from one pin. Dec 26 to Jan 3 is the transition: described, never pooled with a test.
Before and after differ in season and account age as well as look, so a change is context, not proof.

## Roadmap and gates (the weekly run advances these on its own when a gate is met; log each step in ops/implementation-log.md)

| Phase | Work | Gate to start | Gate to finish |
|---|---|---|---|
| 1 Basics | cadence 5/4/5, payoff-first, Instagram renders, reserve, safeguards, ledger | done 2026-12-07 | two weekly packs ship with no gap and no duplicates |
| 2 Painted standard | paintings on every channel, automated planner, painted backups, `ig-layout` | done 2026-12-25 | two weekly packs ship with no gap, no duplicate and no old look |
| 2a Video-pin probe | ONE painted film pin as a capability probe | 10 painted pins published; not before the 2027-01-27 build; the owner told first | it publishes and shows impressions |
| 3 Scale | apply replicated findings; Lent from Feb 10 and Easter Mar 28, 2027 with existing guides; new Lent and Easter paintings when the owner approves them | at least one replicated finding | spring |
| 4 Pre-launch | Buffer upgrade is the owner's decision (YouTube Shorts, first comments, larger queue); launch-week plan | owner approves the cost | launch |

## What we know (FINDINGS only)

None yet. Six test posts and 20 early pins are below every threshold. See `content/insights.md` for observations and hypotheses.

## Decision rules for the health check

- **Fix automatically:** a post in `error`, a media URL that fails, a broken or wrong link, a typo or rule break in a queued caption.
- **Never automatically:** move, rewrite, or delete a queued post because of weak or early numbers.
- **Strategy changes:** only on a FINDING, and they apply to the next pack (written into this file), not to the queue.
