# What we can measure, and how we read it

Audited 2026-12-25 against live data (70 sent posts) on the free Buffer plan. **Unavailable is written "n/a", never 0.**

| | TikTok | Instagram Reels | Pinterest | Where |
|---|---|---|---|---|
| Reach | yes | yes | n/a | Buffer |
| Views or impressions | yes (views) | yes (views) | yes (impressions) | Buffer |
| Average seconds watched | yes | yes, on most | n/a | Buffer |
| Likes, comments | yes | yes | yes | Buffer (comment counts, never the words) |
| Shares | yes | yes | n/a | Buffer |
| Saves | n/a | yes | yes | Buffer |
| Follows from a post | n/a | some Reels only | n/a | Buffer |
| Follower total | n/a | n/a | n/a | the apps; owner may note it in the private `analytics/followers.csv` (date,channel,followers) |
| Completion, retention curve, replays | n/a | n/a | n/a | the apps only |
| Profile visits, bio-link taps | n/a | n/a | n/a | the apps only |
| Outbound clicks | nothing to click | nothing to click | n/a ("pin clicks" are closeups) | Pinterest Analytics |
| Website visits | by referrer and page | same | same | Cloudflare Web Analytics, owner only |
| Waitlist signups | by page only | same | same | D1, read by the twice-monthly check |

## Reading every post at the same age

Collected every evening into the private ledger with the exact time measured and the post's age then. `tools/readings.py` picks the reading closest to
**day 3** (2 to 5 days old), **day 14** (12 to 17) and, for pins, **day 30** (28 to 35), and marks it late if it is more than 0.75, 1 or 2 days off.
A post with no observation in a window is "not read". A number Buffer did not give is blank, never 0. Compare rates (per 100 reached) before totals.
**Pins are never read at day 3**: on this account a pin usually gets its first impressions between day 8 and day 14, so an early zero says nothing.

Every row also says what the viewer saw: objective, ask, opening, feeling, theme, job, layout, paintings, setting, brightness, color,
track, kind of music, length, weekday and hour. `tools/weekly.py` prints a group only from 8 posts, as a pattern to test.

## How sure we are

1. **Counted**: a number with its denominator. 2. **Pattern**: 8 or more posts of a kind differ. A reason to test. 3. **Lead**: a registered
test met its rule. 4. **Adopted**: a second round agreed, or the owner decided. Posts differ in many ways at once, so nothing below 3 is a cause.

## When the website opens (a plan; nothing is built, and the site is not changed from here)

1. **One question per step**: reached → responded → visited the guide → joined → first meaningful act (first journal line, prayer or plan day) →
   back in week two. The last three belong to the product.
2. **Labels already in place**: every pin link carries `utm_source, utm_medium, utm_campaign, utm_content=<post id>, utm_term=<guide>`. They are
   recorded since 2027-01-01 (`proposals/site-attribution/`, deployed; leave out `utm_source = 'test'`; cookieless, first touch, kept for the visit only, no personal data).
3. **What can honestly be attributed**: Pinterest, the pin. TikTok and Instagram, the platform only, through a bio link. Never a single video.
4. **Bio link**: only once the page behind it is ready. One page with a tile per topic would show which topic brought someone.
5. **Privacy**: counts, never people. No pixels, no cross-site cookies, no email in a report, nothing from journals or prayers. Groups under 20
   visits are shown as counts, never rates.
6. **Before any `visit` or `signup` objective outside Pinterest**: the page opens, says what is true today (opening mid-2027, free to start),
   and the owner has said yes.
