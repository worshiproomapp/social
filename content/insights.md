# Performance insights

Observations and hypotheses, each with its denominator. Nothing here is a FINDING (see content/strategy.md for the rules);
the monthly pack treats these as things to test, not rules.

## 2026-12-23 weekly run (Buffer metrics as of Dec 23; report content/reports/2026-12-23.md)
- No FINDINGS. `tt-system`: 1 judgeable post per arm (needs 4 per arm).
- observation: the Dec 18 TikTok payoff video (Psalm 147:3, "For a heart that’s been broken.") is now 272 reach, 65 likes, 3 shares,
  2 comments, 4.61 s average watch of 8 s; every other TikTok so far reached 57-152. One post: a lead, not a pattern.
- observation: the Dec 21 TikTok (Psalm 42:11, "Tell your soul the truth.") drew 4 shares from 130 reach at 1 day old; before Dec 18 the
  channel had 1 share in 877 reach. Too early to judge (under 3 days).
- observation: Pinterest December pins published through Buffer remain at 0-3 impressions at 1-21 days (exception: the Dec 4 grief pin, 57).
  The 30-day reads fall Jan 1-14 (`ops/pinterest-distribution.md`). Stage 3 (pin page public) could not be checked from the cloud run:
  Pinterest refuses automated fetches (robots), so `pin-paper` did not start.
- [reported, Bible Gateway 2026 via TheBlaze, Dec 2026] 44 of Bible Gateway's top 100 verses of 2026 were Psalms; Psalm 23:1-6 held the
  first six places. YouVersion: Romans 12:2 verse of the year; Psalm 91 the most searched passage (as of October). Used: a Psalm 23 pin
  in W53; Romans 12:2 stays an idea for a January "renewal" moment.
- [verified, Buffer changelog "Buffer in 2026"] Buffer added Instagram music, collaborators and Trial Reels (Oct 2026; Trial Reels show a
  Reel to non-followers first, and the connector warns publishing fails below Instagram's follower requirement), AI labels passed to
  TikTok (Jun) and media uploads in the API/MCP (Dec). Trial Reels change how a Reel is distributed, so they are an idea for the owner
  after `ig-identity`, never a change inside it.
- [verified, Social Media Today] Pinterest Predicts 2027 is published (Pinterest claims 90% accuracy over seven years); the trend list is
  in images and PDFs this run could not read. Revisit in the January monthly review.

## 2026-12-21 Instagram creative reassessment (Buffer metrics as of Dec 21)
- observation: the eight Reels sent so far reached 3, 5, 7, 18, 23, 56, 102 and 110 people. The Dec 18 Reel (Matthew 11:28) reached 110
  with 23 likes; the other seven drew 13 likes from 214.
- correction (same day): "too tired to pray" was only in that Reel's caption. On screen it said "For the weary" and "Rest starts with
  three words." Its watch time (2.45 s) was ordinary, with 0 saves and 0 shares. The likes are real; the cause is unknown.
- observation: the strongest post on any channel is a TikTok, Dec 17, Psalm 147:3, "For a heart that’s been broken.": 204 reach, 53 likes,
  3 shares, 4.76 s average watch. On Instagram the same verse under a different headline ("He bends down to broken hearts.") reached 18
  but held 5.08 s, the longest of the four `ig-render` Reels.
- hypothesis: both name a hurt in the reader's own terms, use a short verse (11 and 17 words) and the slow night piano. Against it: the
  Dec 14 strength Reel (a short verse for tired people, brighter music) reached 7. To separate these, vary one at a time across the
  coming weeks: named hurt or not, verse length, music. Two posts are a lead, not a pattern.
- [vendor analysis, 2,200+ viral Christian Reels from accounts of 1,000-100,000 followers, Nov 2026, survivorship bias] daily prayers are
  among the most common ideas and written-on-screen prayers appear in it; verse explainers show a face least often (41%). Supports our
  faceless prayer and single-verse formats; most other ideas there depend on a person on camera, which is off-brand for us.
- [YouVersion, 2026] Romans 12:2 was the most engaged verse, then Philippians 4:6; Psalm 91 was the top search, with anxiety, hope and
  healing among the most common. Ideas: renewal of the mind as a New Year moment; Psalm 91 for one specific night, not as a topic.
- observation: 2 saves and 0 shares across those eight Reels. No Reel so far was written for someone to send.
- [industry reporting of Instagram's head, 2025-2026] watch time, likes per reach and sends per reach weigh most, sends most for
  reaching people who don't follow (Buffer guide, Oct 2026). Buffer's `shares` is the nearest number we get.
- [study, within-account] posts with Instagram's AI label showed no meaningful difference in reach (Fanpage Karma: median 0.23 points
  in favor for Reels across 426 accounts, not significant). Reason enough not to expect the label to decide `ig-identity`.

## 2026-12-15 health check (report: content/reports/2026-12-15.md; Buffer metrics as of Dec 15 ~12:00 UTC)
- No FINDINGS. analyze.py: every comparison below 4 posts / 300 reach per arm. 0 errors, 0 past-due posts.
- observation: TikTok 9 judgeable videos/carousels, 875 reach total (55–132 each), 0 saves, 1 share, 1 comment. Buffer
  aggregate (Nov 15 – Dec 15): 9 posts, 743 reach, 24 likes, avg watch 2.88 s. Still no post past the initial test pool.
- observation: the Dec 12 fast-arm video (anxiety, 18 s) held the longest average watch so far, 6.13 s (34% of length), on
  the smallest reach, 55. One post: not evidence for `tt-system` (that experiment's posts begin Dec 14–15).
- observation: Instagram 7 feed posts (images + carousels) 12 reach in total; Reels 102 (Nov 14), 5 (Dec 3), 23 (Dec 13,
  2 days old), 6 (Dec 14, first `ig-render` arm, 1 day old). `ig-render` arms reach 4 posts each by Dec 25; read from Dec 28.
- observation: Pinterest 20 November pins 442 impressions at 26–35 days; printable reading plan 163 of 442 (37%), 0 saves,
  5 closeups. 8 December pins: 6 impressions at 0–13 days (too early).
- observation: waitlist 3 signups all time (homepage, Nov 3–5), 0 since Dec 1, 0 from guide pages. UTM columns and the
  `landings` table are still absent in D1 (attribution patch not deployed).

## 2026-12-07 audit (37 sent posts, Nov 9 – Dec 6; Buffer metrics as of Dec 7)
- observation: TikTok 6 videos, 89–143 views each, average watch 1.49–3.02 s on 19–37 s videos (5–13% of length). No
  video broke past the initial test pool. Hypothesis: the value (the verse) arrives after viewers decide; tested by `tt-system`.
- observation: Instagram feed posts (images and carousels) reached 1–2 people each (8 reach / 5 posts). Feed posts go mainly
  to followers and the account has almost none. Structural, not a sample-size question: feed paused (cadence.json).
- observation: Instagram Reels: 102 reach (Nov 14, posted on Instagram first) vs 5 reach (Dec 3, the same file as a Dec 1
  TikTok). One pair: a hypothesis, tested by `ig-render`.
- observation: Pinterest 20 November pins: 359 impressions; the printable reading-plan pin 119 of them and 4 of 8 Pin clicks
  (closeups, not site visits). December pins 0 impressions at 1–6 days (too early).
- observation: waitlist 3 signups (Nov 3–5), none since social began; no path from TikTok/Instagram posts to a signup is
  measurable until the attribution patch is deployed.
- observation: every channel was silent Nov 19–30 (TikTok from Nov 16): the switch between the test batch and the December
  pack. Safeguards since: gap guard, reserve, Thursday recovery.

## External research log (evidence level in brackets)
- [reported, 2026-12-25] Instagram's head again names watch time, likes per reach and sends per reach as the main signals
  (Search Engine Journal, Social Media Today, Sprout Social). It is why shares per reach leads our tests. Whether it carries over to TikTok is a hypothesis.
- [verified, 2026-12-25] Real nature sound: National Park Service sound libraries are public domain with credit requested (nps.gov/subjects/sound).
  Freesound files marked CC0 allow commercial use without attribution; check each file's license. Nothing downloaded; any use needs the owner's approval.
- [verified, platform statement] Instagram's head says watch time, likes per reach and sends per reach weigh most; sends
  matter more for reaching non-followers (Social Media Today, 2025).
- [industry analysis] TikTok: watch time and completion carry the most weight (Hootsuite 2026, citing TikTok's help pages).
- [study, conflicting] TikTok format: Buffer (45M posts) finds video earns ~77% more engagement than carousels; Fanpage
  Karma finds carousels earn ~81% more engagement at similar reach. Our own test decides (tt-format, paused for now).
- [study] Instagram: Reels reach 2.25x single images and 1.36x carousels; carousels lead engagement per person reached
  (Buffer, 52M posts).
- [study] Pinterest: video pins earn ~83% more engagement than image pins (Buffer 2026). [verified] Buffer supports video
  pins (4 s–15 min) on business and personal accounts.
- [verified] Hallow's TikTok growth leaned on paid campaigns (TikTok Smart+ case study, Phiture) and celebrity partners:
  not comparable to an organic, anonymous brand.
- [verified] YouVersion: Verse Images are a core shareable feature; most-engaged verse 2023 Isaiah 41:10, 2026 Romans 12:2.
- [anecdote] Bible Chat's TikTok grew on testimonial "I replaced social media with..." videos (newsletter analysis):
  needs faces or invented people, off-brand for us.

## Earlier notes, condensed (Nov 19 – Dec 1; reports in content/reports/)
- Setup verified Nov 19: TikTok auto-publish, Instagram Reel + feed image with alt text, Pinterest board/title/link/alt all
  work through Buffer from GitHub Pages URLs. TikTok strips caption line breaks: write captions that read fine run together.
- observation (Nov 19): 1 like / 132 reach (Philippians 4:6–7) vs 6 likes + 1 share / 132 reach (Psalm 4:8 sleep prayer).
  Hypothesis: personal, moment-specific prayers engage more than a verse alone. One pair; keep testing.
- Nov 24 fix: analyze.py had read total watch time as the average and could not join TikTok posts (Buffer re-hosts video);
  both fixed. Small metric revisions between refreshes are normal (sleep prayer 3.02 s → 2.88 s → 2.86 s).
- hypothesis (Pinterest, Dec 1): Bible-reading-plan pins draw more impressions than verse or prayer pins, and January
  searches should amplify it. One pin; the Dec 17 printable-plan pin and January reading pins test it.
