# Pinterest distribution investigation (open since 2026-12-14)

Why it's open: pins published through Buffer in December have shown almost no impressions so far. This file keeps the
evidence by stage, so no stage gets assumed from another. A redesigned pin is not a fix for a delivery problem, and the
`pin-paper` test can't answer the delivery question.

## The six stages, and how each is observed

| Stage | Observed by | What counts |
|---|---|---|
| 1 Submitted | Buffer post exists (`create_post` answer, listing) | a Buffer id |
| 2 Published | `list_posts` status `sent`, `sentAt` within minutes of `dueAt`, `error` null | sent, no error |
| 3 Publicly available | the pin page (`get_post` externalLink) loads logged out and shows the image, title and destination; the board lists it | checked by hand in a logged-out browser; record date |
| 4 Impressions | Buffer metrics (`impressions`), recorded with the pin's age in `metrics/ledger.csv` | > 0 |
| 5 Engagement | Buffer `saves`, `clicks` (pin clicks/closeups, not outbound) | > 0 |
| 6 Outbound traffic | NOT observable today: Buffer has no outbound-click metric, and the site records no landing attribution (its `subscribers` table has no UTM fields) | Pinterest's own analytics (owner's account) or site attribution, if ever approved |

## Snapshot 2026-12-15 (Buffer metrics refreshed 2026-12-15 11:57 UTC; native pins 2026-12-14 23:23 UTC)

December Buffer pins, all 8: stage 1 and 2 passed for all (sent within 2 minutes, no errors). Stage 3 last checked
2026-12-14 for the pins through Dec 13 (public, on their boards, destination loads); the Dec 15 pin not yet checked.

| Published | Pin | Age (days) | Impressions | Saves | Pin clicks |
|---|---|---|---|---|---|
| Dec 2 | prayer-for-healing | 13.4 | 0 | 0 | 0 |
| Dec 4 | prayer-for-grief-holidays | 11.4 | 6 | 0 | 0 |
| Dec 6 | peace-of-mind | 9.4 | 0 | 0 | 0 |
| Dec 7 | psalm-91 | 8.4 | 0 | 0 | 0 |
| Dec 9 | how-to-pray | 6.4 | 0 | 0 | 0 |
| Dec 11 | prayer-for-strength | 4.4 | 0 | 0 | 0 |
| Dec 13 | where-to-start-mark | 2.4 | 0 | 0 | 0 |
| Dec 15 | anxiety-1-peter-5-6-7 | 0.4 | 0 | 0 | 0 |

Comparison cohorts (same account): 18 native pins of Nov 10 now total 418 impressions at 34 days (median 12.5; one, the
printable plan, 163); at about 13 days their median was 9. Two November Buffer pins: 17 and 9 impressions at 26–28 days;
at 12–14 days, 2 and 9.

Reading: seven of eight at zero is concerning, but five of those seven are under 10 days old, and at 11–13 days December
(0 and 6) is close to November's Buffer pins at that age (2 and 9). The Dec 2 pin, at 13 days with nothing, is the single
clearest worry. No stage-3 failure has been observed. The formal read is at 30 days (pre-registered): the Dec 2 pin reaches
it on Jan 1, the December cohort by Jan 14.

## Competing explanations, and what would move each

1. Age: Pinterest distributes slowly; new pins on a 1-follower account wait. Supported if the December pins reach November's
   numbers by 30 days.
2. Path: Buffer-published pins get less distribution than native ones. Supported if December stays near zero at 30 days
   while a like-aged native control (only with the owner's approval) does not.
3. Account: a new account with one follower and little history; the Nov 10 batch may have had a first-pins boost. Supported
   if November's native pins also stall now (their weekly gain is in the ledger).
4. Topic/search fit: December topics (healing, Psalm 91) compete in crowded searches; the printable plan (a specific search)
   did best. Supported if the search-shaped pins (where-to-start, printable) beat the devotional ones at equal age.
5. Technical: claimed domain, destination quality, board relevance, or a policy flag. Supported by any notice in the
   Pinterest account, a pin missing from its board or from logged-out view, or a destination redirect.

## Checks for each Wednesday run (already in the ledger step; read-only)

- Record every pin's impressions with its age (ledger). Flag any pin public-checked as missing.
- At 30 days per cohort: if the December Buffer median is under 5 while native pins at the same age were 9 or more, write
  the delivery-investigation report in `content/reports/` and list the owner-only checks: claimed website status, account
  notices, and whether one native control pin is approved.
- Never change cadence, boards or posting path because of this file without the owner's decision.
