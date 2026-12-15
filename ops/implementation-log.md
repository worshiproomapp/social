# Implementation log

What changed in the social operation, when, and how it was verified. Newest first. Weekly runs append one line each.

## 2026-12-07: Phase 1 of the optimization audit (approved by the owner the same day)

Audit: "Worship Room social: optimization audit" (Claude doc, private to the owner). Approved: cadence 5/4/5, payoff-first
format, Instagram renders, Pinterest video pins, evergreen reserve, safeguards, ledger, experiment rules, automated reviews.

| Change | Files | Verified by |
|---|---|---|
| Cadence 5/4/5 per ISO week, per-channel caps, Instagram Reels-only (feed paused with revisit rule), transition weeks | `content/cadence.json`, `tools/build.py` | `build.py --check` on every existing pack and the reserve |
| Experiment registry, one running experiment per channel, replication rule; `tt-system` + `ig-render` running | `content/experiments.json`, `tools/build.py` | check rejects not-running or wrong-channel arms |
| Payoff-first renderer (tt, ig, pin); per-line key-phrase underline; size by verse length; phone-size QA | `tools/formats.py` | reserve renders, frames inspected at 270–360 px wide |
| Evergreen reserve: 3 payoff Reels/TikToks + 3 image pins, standing preview | `content/reserve.json`, `media/reserve/`, `previews/reserve/`, `ops/reserve-state.json` | build + QA; preview published |
| Duplicate-safe scheduling (identity = channel + asset; time+caption fallback; recorded ids never recreated) | `tools/reconcile.py` | `tests/test_safety.py` (interrupted run, lost answer, duplicates, pulled posts, time collision, rehosted media, stale manifest, real Buffer state) |
| Cadence-aware gap guard + reserve plan honoring the 5-day review window and the 10-post cap | `tools/coverage.py` | tests on the real Dec 7 Buffer state |
| One run at a time across machines (git-push lock, 3 h stale takeover) | `tools/lock.py` | test with two clones of a bare remote |
| Ledger with measured_at / snapshot_at / age_days, missing kept missing | `tools/ledger.py`, `metrics/ledger.csv` | backfilled 87 rows from 3 snapshots; rerun adds 0 |
| Analyzer: multi-measure video comparison, "watched % (not completion)", PRELIMINARY labels, Pin clicks = closeups | `tools/analyze.py` | report on `metrics/2026-12-07.json` |
| Weekly task prompt rewritten to follow the runbook; Thursday recovery task created (repairs, not just reports) | scheduled tasks "weekly pack", "Thursday recovery" | connectors listed on both: Buffer, Code Remote (+ Cloudflare on recovery) |
| Buffer tags for experiment arms and reserve | `content/buffer-tags.json` | created in Buffer |
| Legacy December queue: deleted two Instagram feed posts (Dec 16 image, Dec 28 carousel; marked pulled) so weekly packs give those slots to Reels; queued December Reels tagged as the `ig-render` identical arm | `content/schedules/2026-12.json` | `list_posts` after deletion |
| Format lab: cinematic Scripture, memorize, reading-plan preview prototypes | `tools/lab.py`, `content/playbook.md` | rendered and inspected; not in any pack yet |
| Attribution patch revalidated against the live Worker, live D1 and current site files; deploy steps written | `proposals/site-attribution/` | patch dry-run clean; e2e 12/12 against wrangler dev with the patch + migration; migration additive and backward compatible |
| Audio and font licenses checked | `content/playbook.md` "Audio" | GeneralUser GS License v2.0 (commercial music use allowed); fonts SIL OFL 1.1 |

Not verifiable until it runs: the first Wednesday run under the new runbook (Dec 9) and the first Thursday recovery
(Dec 10). Both are checked after they fire; findings are logged here.

2026-12-09 weekly run: 2026-W51, 3/4/3 scheduled (TikTok/Instagram/Pinterest; week totals 5/4/5 with the December pack), reserve used: none. Renderer fixes from phone-size QA: payoff verse steps down until the footer stays in the safe zone (Isaiah 9:6 overflowed to y≈1860 on the Reel), long "Go deeper" lines shrink before the wordmark passes the margin, image wordmark never wraps (`tools/formats.py`, `tools/render.py`; verified on re-rendered frames, short verses unchanged at full size). Buffer `upload_asset` now asks for an extra connector permission; `create_post` with media by URL still works, so nothing was blocked.
2026-12-09 verification of the first weekly run (check-in): task SUCCEEDED (19:41–20:14Z); lock taken and released; W51 in Buffer = TikTok 5 (2 payoff + 1 current-system new, 2 legacy), Instagram 4 (all `-ig` payoff Reels, tagged ig-render), Pinterest 5 (3 new + 2 legacy); no duplicates; every new post tagged with its arm; queues 9/8/9 of 10; frames of 4 payoff renders and the control video checked at phone size (verses readable, footers in the safe zone, underlines on the key phrases); safety tests pass. No action needed.
2026-12-10 verification of the first Thursday recovery (check-in): task SUCCEEDED (19:17–19:20Z); lock taken 19:19:29Z and released 19:20:02Z; no posts created in Buffer since the weekly run (list_posts by createdAt: 0), no repo changes besides the lock; W51 was already complete, so "No action needed." was the correct outcome. Both new safeguards have now run live once without side effects.
2026-12-14 instruction reconciliation (social redesign brief, before the Dec 16 run): the video-pin test (roadmap 2a) said both "the W52 pack" and "after Phase 1 is finished"; Phase 1 needs two clean weekly packs and only W51 exists, so 2a now starts with the first pack after W51 and W52 are both clean (earliest W53, built Dec 23). The TikTok reading-plan lab trial (2b) contradicted the playbook's experiments-only rule; the playbook now wins and the trial is on hold until the owner's creative decision (Pinterest reading-season weighting continues). Strategy's stale printable-pin numbers reconciled with dates (163 of 409 at 34 days, 2026-12-14). No queued post, pack, schedule or scheduled task changed; `tests/test_safety.py` passes.
2026-12-14 backward-compatible pack fields: optional `desired_response` and `series` (validated when present), a `creative_version` stamp on every schedule item, and the cadence check now ignores posts the owner pulled (the December pack's pulled Instagram post had made `build.py --check` fail on that legacy pack). Verified: `--check` passes on every pack and the reserve; `tests/test_safety.py` 15/15 and new `tests/test_build_fields.py` pass; a throwaway rebuild of W51's schedule kept every buffer_id and stamped payoff-1/current-1/image-1.
2026-12-14 analyzer: `tools/analyze.py` now applies the registered `tt-system` decision rule (treatment must hold average watch seconds AND be 1.5x on reach per post or likes+shares per 100), with raw counts, medians, ranges, pooled rates and the ratio with the treatment's biggest post removed; it never computes a multiplier from a zero baseline or fewer than 3 interactions, and says INSUFFICIENT EVIDENCE below 4 posts / 300 reach per arm. Verified by `tests/test_analyze_rule.py` (5 cases) and a run on the Dec 9 snapshot.
2026-12-15 health check: 0 errors, 0 past-due, 17 queued (6/5/6), links and media verified, pack checks pass; fixed missing `ig-render: identical` Buffer tag on 2026-12-ig-06 and 2026-12-ig-07 (nothing else changed); metrics snapshot + ledger (+49 rows) + report content/reports/2026-12-15.md; no FINDINGS; waitlist 3 (unchanged), attribution patch still not deployed.
