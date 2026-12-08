# Performance insights

Observations and hypotheses, each with its denominator. Nothing here is a FINDING (see content/strategy.md for the rules);
the monthly pack treats these as things to test, not rules.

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

## 2026-11-19 audit (test batch: 6 Buffer posts Nov 13–18, plus 20 pins scheduled from Nov 10)
- Setup verified: TikTok auto-publish, Instagram Reel + feed image with alt text, and Pinterest board/title/link/alt all work
  through Buffer from GitHub Pages URLs.
- TikTok (2 videos): reach 132 and 130; average watch 2.2 s of 30.5 s and 3.0 s of 37.4 s (about 7–8% of the length).
  Hypothesis: viewers leave before the verse appears. The hook on frame 0 shipped in template 2; the December `tt-pace`
  experiment tests a faster version.
- TikTok engagement: 1 like / 132 reach vs 6 likes + 1 share / 130 reach. The second was the "for tonight" sleep prayer.
  Hypothesis: personal, moment-specific prayers engage more than a verse alone. One pair of posts; test more.
- Instagram Reel (Psalm 23): 100 reach, 6 likes, 1 comment, 0 saves, 0 shares; average watch 3.4 s of 29.3 s.
- Instagram feed image (Isaiah 41:10): 0 reach after 2 days on a 0-follower account. Hypothesis: single images get no
  distribution without followers. One post; the `ig-feed-format` experiment tests carousels against images.
- Pinterest (Buffer pins): 0 impressions after 1–3 days. Normal; judge pins at 30+ days.
- Pinterest (all pins since Nov 10): 131 impressions, 2 closeups, 0 saves across 20 pins. Best single pin: the printable
  reading plan (26 impressions). Too early to judge.
- TikTok strips caption line breaks. Keep TikTok captions as short paragraphs that read fine run together. (Observed, not a metric.)

## 2026-11-24 (monthly pack run; report: content/reports/2026-11-24.md)
- No FINDINGS. Every comparison is below the 4-posts / 300-reach rule.
- TikTok average watch, corrected: 2.06 s (Philippians 4:6–7, 132 reach) and 3.02 s (Psalm 4:8 sleep prayer, 132 reach).
  The analyzer had been reading total time watched (5.08 s, 7.3 s) as the average, and could not join TikTok posts to the
  pack because Buffer re-hosts the video; both fixed in tools/analyze.py (exact `averageTimeWatched`, join by channel + time).
- Instagram: Psalm 23 Reel 100 reach, 6 likes, 1 comment, 0 saves; average watch 3.67 s. Both feed images: 0 reach.
- Pinterest: 22 pins, all under 30 days old (too early). The Nov 10 pins hold 4–41 impressions each; 2 closeups, 0 saves.

## 2026-12-01 health check (report: content/reports/2026-12-01.md)
- No FINDINGS. analyze.py: every comparison below the 4-posts / 300-reach rule. No failures; nothing in the queue changed.
- Observation: TikTok totals 264 reach over 2 videos; avg watch 2.47 s across both (2.06 s and 2.88 s, 30.5 s and 37.4 s long).
  The sleep prayer's average moved 3.02 s → 2.88 s as Buffer refreshed; small revisions like this are normal.
- Observation: Instagram 100 reach over 3 judgeable posts (all from the one Reel); both single images still 0 reach.
  The Dec 1 Jeremiah 29:11 image (first `ig-feed-format` image-arm post) is under 3 days old.
- Observation: Pinterest 283 impressions over 20 pins (197 a week earlier), 0 saves, 5 Buffer clicks (closeups).
  The printable reading plan pin holds 81 of 283 (41 → 81 in a week). All pins under 30 days; judge from Dec 10 at the earliest.
- Hypothesis (Pinterest): Bible-reading-plan pins draw more impressions than verse or prayer pins, and January resolution
  searches should amplify it. One pin; the 2026-12 pack's printable-plan pin (Dec 18) and new-year reading pins test it.
- Observation: waitlist 3 signups all time, all `coming-soon` (homepage), Nov 3–5, before any social post. 0 from guide pages.
  UTM columns and the `landings` table are not in D1 yet, so no signup can be tied to a platform or post.
- Experiments (no arm has a judgeable post yet): `tt-pace` 0/4 per arm, `ig-feed-format` image 0/4 (1 too early), carousel 0/4,
  `tt-format` photo 0/4. The queued December and W49 posts fill most arms by early January.
