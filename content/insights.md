# Performance insights

Observations and hypotheses, each with its denominator. Nothing here is a FINDING (see content/strategy.md for the rules);
the monthly pack treats these as things to test, not rules.

## 2026-12-21 Instagram creative reassessment (Buffer metrics as of Dec 21)
- observation: the eight Reels sent so far reached 3, 5, 7, 18, 23, 56, 102 and 110 people. The best (Dec 18, "too tired to pray", Matthew
  11:28) also drew 23 likes from 110 people; the other seven drew 13 likes from 214.
- hypothesis: one recognizable moment beats a topic. The Dec 18 Reel names a state people know; "Bible verses about strength" (Dec 14)
  reached 7. Two posts, different days: a direction for the writing, not a finding. `ig-identity` pairs hold the moment equal.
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
