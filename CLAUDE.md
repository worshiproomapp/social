# Worship Room social: weekly pack runbook

This repo holds the tools, assets, and published media for Worship Room's scheduled social posts.
Media under `media/` is served by GitHub Pages at `https://worshiproomapp.github.io/social/media/...`,
and Buffer fetches it from there. Use American spelling in everything.

## The brand (non-negotiable)

- Speak only as "Worship Room." Organizational and anonymous: never a founder name, face, or founder story.
- Canonical sentence (use verbatim when describing the app): "Worship Room is an ad-free Christian web app for emotional healing and worship — free to start, with daily devotionals, a Bible reader, reading plans, journaling, an AI Bible guide, a community prayer wall, and worship music."
- Status: pre-launch, opening mid-2027.
- Pricing is "free to start," never a blanket "free." A free printable PDF can be called free.
- Never mention Challenges, Meditate, Local Support (churches, counselors, Celebrate Recovery), "prayer AI," or friends/messaging.
- Never imply counseling, therapy, crisis help, or medical advice. On anxiety, grief, sleep, and health, stay gentle and spiritual and make no promises. If a post touches real distress, it may add: "If you're in crisis, call or text 988." Keep the not-a-substitute-for-care posture.
- Calm, sincere tone. No hype. At most one exclamation point per post (prefer none).
- Public email: contact@worshiproom.com only.

## Scripture

- Quote the World English Bible (WEB) wording exactly, with the reference only. Never print a translation label.
- Check any passage with `python3 tools/web.py PSA:23:1-3` (USFX book codes: GEN, EXO, ... PSA, PRO, ISA, JER, LAM, MAT, MRK, LUK, JHN, ROM, 1CO, 2CO, GAL, EPH, PHP, COL, HEB, JAS, 1PE, 1JN, REV).
- `tools/build.py --check` verifies every video and image passage against the WEB text and every quoted string of 6+ words in captions, alt text, and titles. A pack never ships with a failing check.
- Keep the WEB wording even where it reads unusually (for example "Yahweh").

## Cadence (approved 2026-12-07; the numbers live in `content/cadence.json`)

Buffer Free allows 10 queued posts per channel at any time. Packs are built every Wednesday for the Monday–Sunday week that
starts 5 days later (the owner's review window: he can reply "pull #N"). Targets per ISO week, each a ceiling, not a quota:

| Channel | Per week | Formats | Default time (America/Chicago) |
|---|---|---|---|
| TikTok | 5 | payoff-first videos (8–12 s); 1 current-system video a week while `tt-system` runs | 7:30 PM (sleep/night topics 9:00 PM) |
| Instagram | 4 | Reels only, each its own Instagram render (`ig` placement, its own headline). Feed images and carousels are PAUSED (see `instagram_feed` in cadence.json for when to revisit) | 12:00 PM |
| Pinterest | 5 | fresh image pins 1000×1500, each to a different guide; video pins (`pin` placement) once one has been proven to publish | 8:00 PM |

`tools/build.py --check` enforces the per-channel weekly caps (counting posts already committed in `content/schedules/`), the
14-day guide gap per channel, Instagram Reels-only, and that experiment posts belong to a RUNNING experiment on their own
channel (`content/experiments.json`: at most one running experiment per channel). A pack that ships fewer posts than the
target on purpose (quality bar) says why in `"short": {"<channel>": "<why>"}`; the gap guard then leaves that week alone.
Never pad with filler, near-duplicates, or a recycled image with a new caption.

The review window is checked, not assumed, and measured from when the previews were actually live. At planning time,
`tools/build.py --check` rejects any post not yet in Buffer that would publish less than 5 full days plus 3 hours
(`build_allowance_hours`: render, QA, a rebuild, push, Pages) after the check runs, so a Wednesday build can't use Monday 12:00
for a Reel: use Tuesday, or a Monday evening slot. At scheduling time the binding check uses `preview_live_at` (step 8): a post
earlier than that plus 5 days is moved to the next later default slot in the same week that keeps the caps and guide gap, or
held and reported, never created inside the window. Delayed builds, retries and recovery runs therefore move posts later,
never shorten the window.

The Room (`lamplight-2`, owner's decision 2026-12-15) is a limited challenger, never the default. It enters a pack only as the
lamplight arm of a RUNNING experiment (`pin-paper`, `ig-identity`, `tt-room`), and the check rejects it anywhere else. How to make
and check it: `content/lamplight.md`. Any permanent switch, new channel, higher frequency or account redesign is the owner's own
separate decision.

Naming: the pack id is the ISO week of its posts, e.g. `2026-W51`: `content/packs/2026-W51.json` (`"pack": "2026-W51"`,
`"template": 4`), `media/2026-W51/`, `previews/2026-W51/`, `content/schedules/2026-W51.json`, post ids `2026-W51-tt-01`.
Older monthly packs (`2026-11`, `2026-12`) keep their names; their queued posts count toward each week's target.

## Strategy and measurement (read before writing a pack)

- `content/strategy.md`: purposes, funnel, UTM scheme, platform playbook, content pillars, running experiments, decision rules.
- `content/insights.md`: dated observations and hypotheses with denominators. Only `tools/analyze.py` FINDINGS change strategy,
  and a PRELIMINARY finding is adopted only after a replication agrees (`content/experiments.json` rules).
- `content/playbook.md`: the creative system: the signature series, the format families and their status, QA at phone size.
- `content/experiments.json`: the experiment registry (running / planned / paused / retired) with decision rules.
- `metrics/ledger.csv`: every metric observation with its measurement time and the post's age then (`tools/ledger.py`).
- `content/improvement.md`: the weekly learn-search-try-recommend loop, the craft review, and what the run decides alone.
- `ops/implementation-log.md`: what changed in the operation, when, and how it was verified.
- `content/guides-text/<slug>.txt`: the text of each guide. Context lines, answers and carousel text must come from here.
- `content/schedules/<pack>.json` (written by the build, committed): post ids, purposes, experiments and media URLs, used by `tools/analyze.py`.

## Writing the pack (`content/packs/<pack>.json`; template 4 = template 3 + `payoff`; see `content/reserve.json` for a real template-4 pack)

- Payoff-first videos (`payoff`, the default video from 2026-12-14; renderer `tools/formats.py`): `id`, `kicker`, `head` + `head_em`,
  `quote` (exact WEB) + `key` (the phrase that gets the hand-drawn underline; an exact substring of quote), `ref`, `verify`,
  `go_deeper`, `music` (D/F/G), `seconds` (8–12), and `ig` {`kicker`, `head`, `head_em`} when the same spec also runs on
  Instagram (required: the Instagram render must differ). The quote is readable on frame 0; keep it to ~35 words or fewer.
  A post's channel picks the render: TikTok → `<id>-tt.mp4`, Instagram → `<id>-ig.mp4`, Pinterest → `<id>-pin.mp4` (2:3).
- Experiments: posts carry `experiment` {name, arm} for the RUNNING experiment on their channel only (registry, not the pack).
- Illustrated specs (`illustrated`, a list in a template-4 pack; fields, eligibility, spacing and disclosure in
  `content/illustrated.md`): a post's `media` is the spec id, and the post repeats the spec's checked caption, alt, title and board.
  Renders are `<id>-tt.mp4`, `<id>-ig.mp4` or `<id>-pin.png`, with `creative_version` `illustrated-1` and `ai_generated` true.
- The Room specs (`lamplight`, a list in a template-4 pack; field shape, source records and claims in `content/lamplight.md`): a
  post's `media` is the spec id; the post repeats the spec's checked caption, alt, title and board; renders are
  `<id>-tt.mp4`, `<id>-ig.mp4` or `<id>-pin.png` with `thumbnail_ms` 0 and `creative_version` `lamplight-2`.
- Optional (2026-12-14, internal only): `desired_response`, the one response the post is written to earn (`finish`, `replay`, `like`,
  `save`, `send`, `answer`, `answer-privately`, `follow`, `visit`), and `series` (a recurring series name). `purpose` stays required.
  The build stamps every schedule item with `creative_version` (e.g. `payoff-1`, `current-1`, `image-1`) so we can recover what each viewer saw.

- Template 3 (set `"template": 3`): every post has a unique `id` (`<pack>-<tt|ig|pin>-<nn>`, it becomes `utm_content`), a `purpose`
  (`discover`, `save` or `visit`) and, when it is part of a test, an `experiment` `{name, arm}` declared in the pack's `experiments`
  (hypothesis, metric, arms, min_per_arm). Carry running experiments from `content/strategy.md`; one variable at a time.
- Carousels (`carousels`): cover → 3–6 content slides (verse with a context note, or a plain-answer text slide) → end card. Every
  sentence of a note or answer must come from the linked guide's text (the check enforces this). Pinterest never gets a carousel.
- Videos may add an `"answer"` page (a plain answer from the guide; set the video's `link`) and `"pace": "fast"` for the fast arm of `tt-pace`.
- Pinterest pin URLs use the tracked link the build writes (`tracked_link`). TikTok and Instagram captions keep the clean path.

- Every post links to one guide from `content/guides.json` (the check enforces this). Rotate topics; don't repeat a passage used in the previous 6 weeks on any channel (check content/packs/).
- Topic mix across each month (about 20 posts per channel): anxiety/fear/peace, grief/loneliness/healing (gentle), hope/strength/encouragement, God's love, prayer how-tos (how to pray, morning prayer, the Lord's Prayer, prayer journal, can't sleep), Bible reading (in a year, where to start, printable plans), Psalm 23/91, Jeremiah 29:11. Fit the season (Advent and Christmas in December, new-year reading plans in January, Easter in spring), but link to an existing guide.
- Design: posts use the homepage's "Room in the Margin" look, built by `tools/render.py` from the app's own pieces: the hero galaxy (`assets/bg/`, rendered from the app's galaxy engine), the Parchment leaf with deckled edges and paper grain, Lora display type with one italic emphasis and a hand-drawn First Light underline, small tracked labels, the "Go deeper:" link line, and the script wordmark. Copy the field shape from `content/examples/template-v2.json`. Don't add new visual elements (no emoji, icons, gradients, stock photos, or AI imagery); the restraint is the brand. One
  exception, by the owner's decision (AP-2026-12-15): the individually approved Worship Room paintings in the private art store,
  used only through `illustrated` specs as `content/illustrated.md` allows. Each painting must be approved by both reviews and
  eligible on the post's date, and each post must sit in a RUNNING experiment's illustrated arm, with the platform AI label on
  and the Pinterest disclosure line. The masters never enter this repository; only finished renders of approved posts go to
  `media/`. No other generated imagery, synthetic presenters, artificial testimonials, voice imitation or imitation of
  protected creative work.
- Videos: `kicker` (short label, e.g. "When you can't sleep"), `hook` (shown big on frame 0; a short, plain question or promise) with `hook_em` (the one word or phrase in it that gets italic + the underline), optional `leadin` (an italic line on the paper, e.g. "For a mind that won't settle, a word to rest on:"), `pages` (verse chunks of ≤ ~24 characters each, one per line; optional prayer page with `"style": "prayer"` and a `label` such as "A prayer for tonight"), `go_deeper` (the guide's name as people would search it), and `music`: D (warm), F (slow night: sleep, grief), or G (open, hopeful). Aim for 20–30 seconds: one verse page, plus a prayer page only when the topic is prayer. Prayers must be Worship Room's own words (short, humble, no promises).
- Images (Instagram 1080×1350, Pinterest 1000×1500): `kicker`, `headline` (for pins, the search query itself, e.g. "What to pray when you can't sleep.") with `headline_em`, optional `leadin`, `quote` + `ref` + `verify`, `go_deeper`, and `bg` (14000, 26000 or 38000: rotate the three galaxy stills). Keep quotes to ~45 words or fewer; use `size` to shrink the verse only when needed.
- Words: every new post follows `content/playbook.md` "The writing standard" (one person in one moment; something whole to keep on screen; a varied opening; at most one ask).
- Captions: open inside the moment (Pinterest titles stay search phrases), include the passage text when there is one, one or two sentences of reflection, "from Worship Room:" plus the guide path, and 3–4 relevant hashtags. Pinterest gets a keyword title (the search query), a description, alt text, and a board: "Prayers", "Bible Verses for Hard Days", or "Bible Study & Reading Plans".
- Alt text describes the image literally: background, heading, the full quote with reference, the footer, "Worship Room, worshiproom.com."

## Weekly run (what the Wednesday scheduled task does)

Everything here is idempotent: rerunning any step after a failure is safe. Never call `create_post` outside step 8's loop.

1. Attach and clone this repo (push access), `pip install --break-system-packages --no-deps tinysoundfont`, confirm `ffmpeg`,
   Playwright and Chromium. Run `python3 tests/test_safety.py`, `python3 tests/test_identity.py`, `python3 tests/test_lamplight.py`,
   `python3 tests/test_illustrated.py` and `python3 tests/test_ig_identity.py` (all must pass). Then attach the PRIVATE art store `worshiproomapp/social-art` (add_repo,
   read access), clone it to /home/claude/art, `export WR_ART_STORE=/home/claude/art`, and run
   `python3 tools/illustrated/verify_store.py`. Write its one-line result in this run's log line. If the store can't be attached or
   fails verification, build the current look only (no illustrated posts) and say so in step 11. Never copy anything from the
   store into this repository, except the finished post specs for the pack being built (step 4), as text in its pack file.
2. `python3 tools/lock.py acquire weekly-<pack>`. Exit 2 = another run (the Thursday recovery) holds it: stop and report nothing.
3. Buffer: `get_account`; `list_channels`; `list_posts` status scheduled AND status sent since last Monday, saved together to
   `ops/buffer-<date>.json` (not committed; it holds captions only, no personal data). `list_posts` with `includeMetrics`
   (status sent, last ~8 weeks) → `metrics/<date>.json`; `python3 tools/ledger.py metrics/<date>.json`;
   `python3 tools/analyze.py metrics/<date>.json --out content/reports/<date>.md`.
   Every report from 2026-12-23 opens with the Wednesday brief (`content/improvement.md`), written once the pack is built.
   While `ig-identity` or `ig-rotation` has published Reels, replace the report's "Creative read" TODO with your own reading, after looking at
   each new Reel at phone size next to its numbers. Three short parts: **What we saw** (counts, by Reel), **What we think**
   (each line starts "Hypothesis:" and names the Reels behind it; compare opening line, job, length, picture and ask, not just
   the arm), **What we'll try next** (the change that goes into both arms of the week being built, logged in `content/improvement.md`; never a change to the
   test's rules, and never a reason to rewrite a queued post). Then follow the rest of the weekly loop in
   `content/improvement.md`: the searches, the craft review lines and at most two recommendations. Special reports: 2027-01-13
   carries the recommended TikTok and Pinterest transition timeline; 2027-02-03 evaluates `ig-identity` on its own 16 Reels and
   recommends (performance, audience response, brand quality, each named), with no forced winner. Never write that a system is winning unless the verdict line says so.
   First Wednesday of a month: also write `content/reports/<YYYY-MM>-review.md` (what ran, what was decided, what's next,
   external research: see "Research" below) and update `content/strategy.md` only from analyzer findings.
4. Apply the next due step of `content/strategy.md` "Roadmap and gates" (e.g. the one video-pin test once Phase 1 is
   finished). Lab formats (`tools/lab.py`) stay out of live packs until they enter as an experiment arm (`content/playbook.md`).
   The Room (roadmap 2d): for each planned experiment with `lamplight_arms` on a channel, read its `starts_after`. If every
   condition holds today (check each one and write the evidence in the log line), set its `status` to `running` with
   `since` = today, then fill that week exactly as its `cohorts` say. Slot by slot, balance topic, occasion, passage length,
   weekday and time, split the favorable dates across arms, and never give every New Year resource to one arm. Write the
   lamplight specs per `content/lamplight.md`. If any condition fails, build the current look and log why. Never start a test
   that a prior read hasn't released (one running experiment per channel). Never move a challenger earlier than its window.
   `ig-identity` (roadmap 2e, owner's decision 2026-12-21): The Room against the illustrated paintings on Instagram, four weeks,
   target start the 2026-12-30 build. First close `ig-render` (read its Dec 28 review; set `retired` with the result; do this in
   the Dec 30 run). W53 Instagram Reels carry no experiment tag. Read `starts_after`; if it doesn't hold, follow it. If every condition holds today (check each one and write the evidence in the log line), then in
   this pack's commit: set its `status` to `running`, `since` to today and `start_week` to this pack id, and set
   `content/illustrated.json` `"enabled": true`. Then fill the week exactly as its `weekday_plan` says (the build enforces it).
   W01 and W02 are already written and reviewed: copy the `illustrated`, `lamplight` and `posts` entries for this pack from the
   store's `specs/ig-identity.json` (W01 unchanged; W02 may be improved in both halves of a pair, `content/improvement.md`; if the start slips, move their dates onto the same weekday plan). W03 and W04 have
   briefs in the same file: write their specs to the playbook's writing standard, using what the earlier weeks showed, with
   paintings chosen by `tools/illustrated/select.py`. Every post carries `pair`, `theme`, `job`, `purpose` and
   `desired_response`; the build checks that the two halves of a pair match. `content/holds.json` keeps other packs off the guides
   and passages these Reels use. The old galaxy look is an emergency fallback in these weeks: a post with a `fallback` reason,
   no tag, reported in step 11. While it runs, apply its `monitoring` rules every week.
   `ig-rotation` (owner's decision 2026-12-21) follows it without a gap: the run that builds the week after `ig-identity`'s fourth
   (target 2027-01-27, pack W05) sets `ig-identity` to `reading` and `ig-rotation` to `running` with `since` and `start_week`, then
   keeps 2 Room and 2 painted Reels a week in matched pairs on the repeating weekday plan. It is recorded and read apart from
   `ig-identity`, in four-week blocks. A change of the split is recommended, never made, by the run.
   The galaxy look is retired on Instagram from 2027-01-04 (`content/cadence.json` `instagram_look`): emergency fallback only.
   Write `content/packs/<pack>.json`, filling each channel to its target minus what legacy packs already hold that week
   (`python3 tools/coverage.py ops/buffer-<date>.json` shows the counts). Then `python3 tools/build.py content/packs/<pack>.json --check` until it passes.
5. `python3 tools/build.py content/packs/<pack>.json` renders `media/<pack>/`, `previews/<pack>/`, `content/schedules/<pack>.json`, `build/<pack>/schedule.json`.
6. QA (content/playbook.md "QA"): Read every PNG; pull frames at 0 s, 1.5 s, the midpoint and the last frame of every video
   and look at them scaled to 360 px wide (phone size). Fix and rebuild anything off. For lamplight renders, also run
   `python3 tools/lamplight/qa.py media/<pack> /tmp/qa` and look at every sheet (`content/lamplight.md` "QA"). For illustrated
   renders, also look at the frames at 360 px and at the Instagram 3:4 grid crop. Before scheduling a pack with illustrated
   posts, `tools/build.py --check` must pass on the WHOLE pack (illustrated and control posts, every channel).
7. Commit media, previews, schedule, pack, ledger, reports and an empty write log (`{"intents": {}}`); push; wait 2 minutes for Pages (the sandbox can't reach
   github.io or the Pages API; Buffer's own fetch in step 8 is the check, with its retry).
8. Schedule, duplicate-safe. The write log `content/schedules/<pack>.writes.json` (committed) carries `preview_live_at` and
   one entry per post: `{stage, at, asset_ids}`. Stages: `uploaded` (upload_asset done, create not called), `create-sent`
   (create_post called, answer pending or lost), `created` (Buffer id known), `refused` (Buffer answered with a validation
   error, so nothing was created). Write the entry BEFORE the call it describes, and commit and push the log after every
   create attempt, so a run that dies mid-loop leaves the next run (or the Thursday recovery) the truth.
   `preview_live_at`: the time of the first `upload_asset` from this pack's `media/<pack>/` that returned ready (Buffer
   fetched it from Pages, which proves the commit and its previews are live). Set it once; never move it earlier.
   Loop:
   a. `list_posts` with status scheduled, sending, sent, error, draft and needs_approval, since last Monday →
      `ops/buffer-now.json`; then `python3 tools/reconcile.py build/<pack>/schedule.json ops/buffer-now.json
      --record content/schedules/<pack>.json --writes content/schedules/<pack>.writes.json --now <listing time, ISO UTC>`.
   b. Exit 3 (`duplicates`, strong evidence only): delete only the listed extra Buffer ids, then go to a. `suspect` ids are
      weak look-alikes: never delete them; report them.
   c. For the FIRST id in `to_create`: check the channel's queue is under 10; `upload_asset` (log `uploaded`), wait until
      ready (`list_assets`); log `create-sent`; `create_post` (mode customScheduled, schedulingType automatic; dueAt = the
      `moved[id].to` time when reconcile moved it, else the item's time; field mapping below). Log the answer (`created`
      with the id, or `refused` with the error text only when Buffer clearly rejected the request; a timeout or anything
      unclear stays `create-sent`), push the log, and go back to a. Never retry a create without re-running a.
   d. Stop when `to_create` is empty. Never create anything listed under `ambiguous`, `held` or `window`: an earlier write
      whose identity is uncertain is resolved only by a later listing (reconcile clears it once two listings 30+ minutes
      apart confirm nothing was created) or by the owner. Report every ambiguous, held, window or suspect post in step 11,
      and add each `window` post to the pack's `"short"` with the reason.
   Media: the Buffer connector attaches media by asset id. An upload creates no post and may be repeated safely. Buffer may
   re-host the file, so reconcile also identifies a post by its full caption (unique on the channel), never by a caption
   opening or a time alone; an owner's edits to a post's caption or time are respected and never undone.
   Field mapping: TikTok text = caption, video asset with `thumbnailOffset` = `thumbnail_ms` (carousel: `images` in order with
   `altText`). Instagram Reel: `metadata.instagram = {type: "reel", shouldShareToFeed: true}`. Pinterest:
   `metadata.pinterest = {boardServiceId, title, url: tracked_link}`, text = caption, image `altText` (video pin: video asset).
   Illustrated items (`ai_generated: true`, creative_version `illustrated-1`; OFF unless content/illustrated.json enables it):
   TikTok `metadata.tiktok.isAiGenerated = true`, Instagram `metadata.instagram.isAiGenerated = true` (Pinterest has no Buffer
   flag; the PNG carries IPTC DigitalSourceType in XMP). TikTok/Instagram captions already carry any soundtrack credit.
   Tags: pass `tagIds` from `content/buffer-tags.json` for the post's experiment arm (`<name>:<arm>`), and `reserve` for reserve posts.
   If Buffer rejects a media URL, wait two minutes and loop again (max 3 times), then leave it in `to_create` and report it.
9. Gap guard: `python3 tools/coverage.py ops/buffer-now.json --plan`. Append every proposed item (they are complete schedule
   items with ids like `reserve-tt-01@2026-12-17`) to `content/schedules/reserve-used.json`, commit and push, then schedule
   them with the same loop as step 8, using `content/schedules/reserve-used.json` as the schedule file and
   `content/schedules/reserve-used.writes.json` as its write log (media is already live under `media/reserve/` and has been
   reviewable for weeks, so its `preview_live_at` stays empty). The next pack renders a replacement for each reserve item used (same 3 per channel).
10. Commit, push, `python3 tools/lock.py release weekly-<pack>`.
11. Final message (the push notification): only if something needs the owner (a blocker, auth, cost, privacy) or a post was
    held/failed. While `ig-identity` or `ig-rotation` runs: name any published painted Reel that has comments, so the owner can read them in the
    app (Buffer shows counts, not text). After the first painted Reel publishes, confirm `get_post` shows `isAiGenerated`; if not,
    pause per the experiment's monitoring rules and start with ACTION NEEDED. Otherwise: the schedule line (preview link,
    counts per channel, first post date), then the five-part Wednesday brief, about 150 words in all. While `ig-identity` or
    `ig-rotation` has published Reels, item 2 includes Room vs painted so far with the verdict line. Append one line to
    `ops/implementation-log.md` ("<date> weekly run: <pack>, n/n/n scheduled, reserve used: none").

## Thursday recovery (the second scheduled task)

Thursday 1:17 PM CT. Read-only unless something is wrong; it repairs instead of only reporting:
1. Clone, `tools/lock.py acquire recovery-<date>` (exit 2 = a run is active: stop).
2. `list_posts` → `python3 tools/coverage.py ... --plan` for this week and next.
3. If next week's pack exists in the repo but isn't fully scheduled: run Weekly run step 8 for it with its write log. (Scheduling
   needs no art store: the renders are already in `media/`. Building a missing pack with illustrated posts needs it: attach and
   verify the store as in Weekly run step 1, or drop those posts with a `short` note.) The
   window is measured from its `preview_live_at` (set as in step 8 if the log has none yet); reconcile moves or holds anything
   inside it, and held posts are noted in `"short"`. The review window is never skipped. Ambiguous writes from Wednesday
   are re-listed here; they are created only once reconcile confirms they don't exist.
4. If no pack exists for next week (the Wednesday run failed): run Weekly run steps 3–8 for posts dated 5+ days out.
5. Then step 9 (gap guard) fills any remaining shortfall from the reserve, which is always reviewable at
   `previews/reserve/` at least 5 days before use.
6. Release the lock. Notify only if it repaired something (one line: what failed, what it did) or could not repair it.

## Research (an ongoing duty)

Monthly review: look for new creative examples from Christian, devotional, prayer, Bible and adjacent wellness brands (their
websites, press, case studies, ad libraries, YouTube, any public page that loads), platform capability changes (Buffer, TikTok,
Instagram, Pinterest), seasonal topics for the next 6 weeks, and search opportunities. Log findings in `content/insights.md`
as observations with their source and evidence level (verified / reported / anecdote / hypothesis). Develop original ideas;
never copy assets, identities or wording.

Older packs' media must stay in `media/` until every post that uses it has published. `media/reserve/` stays permanently.
