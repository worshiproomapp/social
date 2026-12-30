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
- `tools/build.py --check` verifies every passage on screen and every quoted string of 6+ words in captions, alt text, and titles against the WEB text. A pack never ships with a failing check.
- Keep the WEB wording even where it reads unusually (for example "Yahweh").

## The look: original paintings, always (owner's decision 2026-12-25)

- Every post on every channel is an approved original painting with Worship Room's own words, in one of four layouts:
  **Room** (the painting in a framed arch), **Immersive** (the painting fills the screen), **Daily** (the painting above a quiet
  reading field) and **Pinterest editorial** (the painting above one complete useful page), or in a **story** (two or three full-screen
  paintings, `tt-story` only). Renderer: `tools/illustrated/layouts.py`, `creative_version` `painted-3`: words are a still layer above the
  moving picture, the lightest readable shade is chosen by measurement, and the sound loops without a fade. The quality benchmarks are the Daily Hub paintings and Collection 2.0.
- The two earlier looks (the star-field cards and the procedurally drawn window scenes) are retired with **no exception**. The code for
  them stays only so old posts can be read; `tools/build.py --check` and `tools/reconcile.py` refuse them on every channel from
  2026-12-26, including from the backup set, recovery and old schedules. Never work around that refusal.
- If a painting is missing, damaged or not eligible: another eligible painting, then an approved painted backup, then an **open slot
  that is flagged for the owner**. Never a lower standard, never filler.
- ChatGPT (the owner's creative director) paints and directs the art and music. This operation composes, writes, animates, checks,
  schedules and measures. It never generates, repaints or retouches artwork, and draws nothing over a painting.
- The art lives in the PRIVATE store `worshiproomapp/social-art` (masters, music, register, crops, ready-written posts). Masters never
  enter this repository; only finished renders of posts go to `media/`. No other generated imagery, no stock art, synthetic
  presenters, testimonials, voice imitation or imitation of protected work.
- **Rest and companions:** `rest` in the register or in `catalog/tracks.json` is reversible and applies to new posts only. Companion paintings
  (one place at two hours) share one 35-day rest; The First Shop Open appears only in a story with The Last Shop Open.
- Holds and restrictions in the register stand: Feed is held; Toast on Tuesdays (Central) only; seasonal and care rules as written.

## Cadence (numbers in `content/cadence.json`)

Buffer Free allows 10 queued posts per channel. Packs are built every Wednesday for the Monday-Sunday week that starts 5 days later
(the owner's review window: he can reply "pull #N"). Targets are ceilings:

| Channel | Per week | Layouts | Days and time (America/Chicago) |
|---|---|---|---|
| TikTok | 5 | Room, Immersive, Daily, rotating; in W03 to W06 `tt-story` (2 stories + 2 single paintings, 18 s, Tue to Fri 7:30 PM) + 1 regular on Sunday | Tue Wed Thu Fri Sun, 7:30 PM (sleep and night topics 9:00 PM) |
| Instagram | 4 Reels | 2 Room + 2 Immersive (`ig-layout`); Daily only as a backup or outside the test | Tue Wed Thu Sat, 12:00 PM |
| Pinterest | 5 | Pinterest editorial, each to a different guide | Mon Wed Thu Fri Sun, 8:00 PM |

The check enforces: weekly caps and slot collisions (counting everything in `content/schedules/`, reserved posts included), 14 days per
guide and channel, 42 days per Scripture passage on any channel, 35 days per painting and channel (5 days across channels), 10 days per
melody family and channel, holds, and one running experiment per channel. A pack that ships fewer posts on purpose says why in
`"short": {"<channel>": "<why>"}`. Never pad.

**Reserved posts** (`content/schedules/<week>-reserved.json`) are already in Buffer by the owner's approval. They count toward the week
and are never rebuilt, moved, replaced or doubled. 2027-W01 has two: TikTok Tue Jan 5 and Fri Jan 8, so W01 needs 3 TikToks.

**The review window** is checked, not assumed. At planning, the check rejects a post that would publish less than 5 days and 3 hours
after it runs. At scheduling, `preview_live_at` (step 8) plus 5 days is the limit; reconcile moves a post to a later slot in the same week
or holds it. Delayed builds and recoveries move posts later, never shorten the window. (The Dec 26 to Jan 3 posts were a one-time waiver.)

Naming: pack id = ISO week, e.g. `2027-W02`: `content/packs/2027-W02.json` (`"pack": "2027-W02"`, `"template": 4`), `media/2027-W02/`,
`previews/2027-W02/`, `content/schedules/2027-W02.json`, post ids `2027-W02-tt-01`.

## Strategy and measurement (read before writing a pack)

- `content/playbook.md`: the writing standard and QA. `content/illustrated.md`: spec fields, eligibility, rights.
- `content/disclosure.md`: which posts carry an AI label. Decided per post by the build, never by hand, never for all.
- `content/engagement.md`: one objective and at most one ask per post. `content/measurement.md`: what is available, day-3 and day-14 readings.
- `content/improvement.md`: the weekly loop (look, learn, search, try, recommend) and what the run decides alone.
- `content/strategy.md`: purposes, funnel, UTM, pillars. `$WR_ART_STORE/analytics/insights.md`: dated observations with denominators.
- `content/experiments.json`: the registry. Running: `ig-layout`. Planned: `tt-story`
  (the W03 build starts it if its `starts_after` conditions hold). Only `tools/analyze.py` verdicts change strategy, and a PRELIMINARY
  finding is adopted only after a replication agrees. Retired tests keep their results and are never reopened or pooled.
- **Performance data is private** (owner, 2026-12-25). Ledger, snapshots, reports, insights and the Pinterest file live in `$WR_ART_STORE/analytics/`
  (the private store), never in this repository, its commit messages or its previews. `tools/private.py` refuses a public path.
- `ops/implementation-log.md`, `content/guides-text/<slug>.txt` (guide wording).

## Writing the pack

Start from the plan: `python3 tools/illustrated/plan_week.py <pack> --json /tmp/plan.json` gives every open slot its layout, painting,
soundtrack and free guides, and lists posts already written in the store. Change a choice when the writing asks for it (the check still
applies); say why in the log if you do. Write the words for that painting: the picture and the sentence should need each other.

- The pack has `videos: []`, `images: []`, `illustrated: [specs]`, `posts: [...]`. `content/reserve.json` is a real example of every layout.
- A spec: `id`, `art_id`, `track` (videos), `guide`, `purpose`, `desired_response`, one block per placement and `posts` with the checked
  caption, alt (Pinterest: also title, board). A post repeats its spec's caption, alt, title and board exactly.
- `tt` / `ig` block: `layout` (`room`, `immersive`, `daily`), `label`, `hook` + `hook_em`, `body` + `body_kind` (`prayer`, `reflection`,
  `instruction` = the guide's own words, `scripture` = exact WEB with `body_ref`; a part of a verse needs `excerpt: true`), optional `close`,
  optional `verse` {text, ref}. `|` forces a line break. At most 34 words on screen. Words that don't fit are an error: cut words.
- `pin` block: `layout: "pin"`, `label`, `title` + `title_em`, `rows`: `["p", text]` (Scripture or the guide's words), `["v", verse, explanation]`,
  `["ref", "Psalm 23:4"]`, `["t", label, cell, cell]`, `["tip", our own line]`; `verify` for a passage without a `ref` row; `ah` sets the art height.
- `story` block (`tt-story`): `seconds: 18`, `scenes`: two or three of {`art_id`, `label`, `hook`, `hook_em`, `body`, `body_kind`, `close`, `until`}. `seconds: 18` on
  a single film too; it needs an 18 s track.
- TikTok and Instagram never share a file, a hook or a caption.
- Posts: `id`, `channel`, `when`, `when_label`, `media` (spec id), `purpose` (`discover`, `save`, `visit`), `desired_response`, `objective`, `cta` (+ `cta_text`),
  `opening`, `emotion`, `link` (one guide from `content/guides.json`), `series`; in `ig-layout` also `experiment` {name, arm} with arm = layout, `pair`, `theme`, `job`.
- Words follow `content/playbook.md`: one person in one moment, something whole to keep, a varied opening, at most one ask, no guilt, no
  bait, no filler, few hashtags (3-4), and no closing formula repeated from the last two weeks on that channel.
- Captions: open inside the moment; "from Worship Room:" plus the guide path. Pinterest: a keyword title, a description (no AI line:
  `content/disclosure.md`), literal alt text, and a board: "Prayers", "Bible Verses for Hard Days" or "Bible Study & Reading Plans".
- Topics rotate across anxiety and peace, loneliness, hope and strength, God's love, prayer how-tos, Bible reading, Psalms 23 and 91,
  Jeremiah 29:11, and the season. Grief and healing need a care review and are never chosen automatically.
- **Music:** the planner varies the lead instrument and rests each melody family 10 days. A track is usable only when `store.track_blocked()`
  returns nothing: rights cleared, owner approved, not resting, sound check passed (`tools/illustrated/audio_qa.py`). New and repaired tracks wait for
  the owner's ear; his answer is recorded with `tools/illustrated/approve_audio.py`, never assumed. Use only tracks in the store's register whose
  `soundtrack.rights` or original record clears them; pass any credit into the caption (the check requires it). Never download, license or
  connect a library on your own. Nobody here can hear: report measured loudness, peaks and loop ends, never "sounds good".

## Weekly run (what the Wednesday scheduled task does)

Everything is idempotent. Never call `create_post` outside step 8's loop.

1. Get this repo (push access) and the private store `worshiproomapp/social-art` (both are attached to the scheduled task; otherwise
   `add_repo` with push access: only `analytics/` is ever written there). Set `WR_ART_STORE=<store path>` in every shell call (it does not carry over). `pip install --break-system-packages --no-deps
   tinysoundfont`; confirm `ffmpeg`, Pillow, numpy and `cv2` (opencv-python-headless). Run every suite: `for t in tests/test_*.py; do python3 $t; done`
   (all must pass) and `python3 tools/illustrated/verify_store.py` (log its line).
   A damaged file: the planner skips that painting; go on and report it. No store at all: skip steps 4-8, go to step 9 (painted backups
   need only this repo), and start the message with ACTION NEEDED.
2. `git switch main` in both clones (they may arrive without a branch). `python3 tools/lock.py acquire weekly-<pack>`. Exit 2 = another run holds it: stop and
   report nothing. Any other error: stop and report it.
3. Buffer: `get_account`; `list_channels`; `list_posts` scheduled AND sent in the last 9 days → `ops/buffer-<date>.json` (not committed).
   `list_posts` with `includeMetrics` (sent, last 8 weeks) → `/tmp/metrics.json`; `python3 tools/collect.py /tmp/metrics.json --run weekly`;
   `get_post` for each post published since the last run → `python3 tools/disclosure.py record <files>`, then open each live post signed out if a browser is available and record what it
   shows with `disclosure.py seen` (`content/disclosure.md`; otherwise it stays unknown); then `python3 tools/weekly.py ops/buffer-<date>.json --out $WR_ART_STORE/analytics/reports/<date>-facts.md` (published, next, this week against before);
   `python3 tools/analyze.py /tmp/metrics.json --out $WR_ART_STORE/analytics/reports/<date>.md`. The report opens with the Wednesday report
   (`content/improvement.md`), written once the pack is built, and its "Creative read" is your own: look at each new post at phone size next
   to its numbers. **What we saw** (counts), **What we think** (lines start "Hypothesis:" and name the posts), **What we'll try next** (goes into
   both arms). Never say a layout is winning unless the verdict line does. First Wednesday of a month: also `<YYYY-MM>-review.md` there.
4. `python3 tools/illustrated/plan_week.py <pack>` BEFORE writing the pack file. Copy posts marked `written` from the store's `specs/` (`ig-layout.json`, `written.json`,
   `tt-story.json`: both the specs and the posts, exactly; W02 may be improved in both halves of a pair). W01 is complete there. On Jan 13 (W03)
   first follow "Openings and retention" in `content/improvement.md` (a retention test may go before `tt-story`; the owner's answer decides). Only if `tt-story` is next: check its
   `starts_after`; if it holds, set it `running` with `since`, else follow its fallback. Write the rest. Instagram: two matched pairs, each one Room and one Immersive
   Reel with the same theme, job, purpose and desired response on different guides, on the plan's weekdays; briefs for W03 and W04 are in the
   same file, later pairs are yours. Write `content/packs/<pack>.json`; `python3 tools/build.py content/packs/<pack>.json --check` until it passes.
   A slot the plan marks `backup`: leave it for step 9. A slot marked `shortage`: leave it open, name it in `"short"`, report it.
   Every guide you link must open: fetch each `https://worshiproom.com/guides/<slug>` once (WebFetch or the browser; if neither can reach it, say
   "links not checked"; try each once, never wait on a permission nobody can answer).
5. `python3 tools/build.py content/packs/<pack>.json` renders `media/<pack>/`, `previews/<pack>/`, the schedules and `build/<pack>/schedule.json`
   (seconds per video), measures the sound of every film and stops on a fade, silence, clipping, a click, or a film a phone can't play.
6. QA (`content/playbook.md`): Read every pin; pull frames at 0 s, midpoint and the last frame of every video, at 360 px wide and at the Instagram
   3:4 grid crop. Is the painting clear, the subject uncovered, every word easy to read, the week varied side by side? Then the craft review.
   Measure loudness (about -18.5 LUFS, peaks under -1.5 dBFS) and that first and last frames match. Fix and rebuild anything off.
7. Commit and push the store's `analytics/` (see "Daily readings"). Then commit media, previews, schedule, pack and an empty write log (`{"intents": {}}`); push; wait 2 minutes for Pages.
8. Schedule, duplicate-safe. The write log `content/schedules/<pack>.writes.json` (committed) carries `preview_live_at` and one entry per
   post: `{stage, at}` with stages `create-sent` (called, answer pending or lost), `created` (id known), `refused` (Buffer clearly rejected it).
   Write the entry BEFORE the call; commit and push after every attempt. `preview_live_at` = the push time plus 2 minutes, set once,
   confirmed by the first create that Buffer accepts (it fetches the media from Pages); never earlier (on a later day: the commit that added the media, plus
   2 minutes; if in doubt, now). Each `create-sent` entry also carries `when`, the time actually sent. Loop:
   a. `list_posts` with status scheduled, sending, sent, error, draft, needs_approval since last Monday, every page → `ops/buffer-now.json` (as saved by the connector; the tools read its shapes and stop on anything else);
      `python3 tools/reconcile.py build/<pack>/schedule.json ops/buffer-now.json --record content/schedules/<pack>.json --writes
      content/schedules/<pack>.writes.json --now <listing time, ISO UTC>`.
   b. Exit 3 (`duplicates`): delete only the listed extra ids, then a. `suspect` ids: never delete; report.
   c. For the FIRST id in `to_create`: queue under 10; log `create-sent`; `create_post` (customScheduled, automatic, dueAt = `moved[id].to` or the
      item's time). Log the answer; go back to a. Never retry a create without re-running a.
   d. Stop when `to_create` is empty. Never create anything under `ambiguous`, `held`, `window` or `retired`; report them.
   Media: `upload_asset` with the item's public URL, wait for `ready`, check that its `size` equals the file's, then attach the id: `assets: [{"video": {"id": ...,
   "metadata": {"thumbnailOffset": 0}}}]` or `[{"image": {"id": ..., "metadata": {"altText": ...}}}]` (proven 2026-12-25). If the upload is refused, attach by
   `"url"` instead of `"id"`. Create ONE post first and read it back (media, time, AI label) before the rest.
   After the last create: `get_post` for every new post, each answer saved to a file, then `python3 tools/disclosure.py record <files>`. Exit 4 = a required label is missing: `edit_post` it now. Never ask for a reconnect.
   A post marked `leaves_test` in `moved` gets no test tag. Reconcile exit 6 = `preview_live_at` is missing: set it, never go around it.
   Metadata: `isAiGenerated` is the item's own `ai_label` (reconcile prints it under `ai_label`), sent as `true` or `false`, never left out. TikTok `{"tiktok": {"isAiGenerated": <ai_label>}}`;
   Instagram `{"instagram": {"type": "reel", "shouldShareToFeed": true, "isAiGenerated": <ai_label>}}`;
   Pinterest `{"pinterest": {boardServiceId, title, url: tracked_link}}`. Tags: `content/buffer-tags.json` when the arm has one.
   If Buffer can't fetch the media, wait two minutes and loop (max 3 times), then leave it and report it.
9. Gap guard: `python3 tools/coverage.py ops/buffer-now.json --plan`. A slot the owner emptied by pulling a post may be filled by a painted backup, never by the pulled post. Append every item in `plan` to `content/schedules/reserve-used.json`, commit,
   push, and schedule it with step 8's loop (write log `reserve-used.writes.json`; no `preview_live_at`). Exit 5 / `shortages`: append each to
   `ops/open-slots.json` (channel, time, why, date found), leave the slot open, and report it. Replace each used backup in the next pack's
   commit (same layout and channel, 3 per channel, then update `ops/reserve-state.json` `visible_since`).
10. Commit, push, `python3 tools/lock.py release weekly-<pack>`.
11. Final message, plain words, about 200: the schedule line (preview link, counts, first post), then the Wednesday report's ten points
    (`content/improvement.md`), one line each. ACTION NEEDED
    first when something does (a shortage, a damaged painting, a held or failed post, access). Name any published post with comments. If step 3's `disclosure.py record`
    gave exit 4 (a label that was NEEDED is missing), that goes first, as ACTION NEEDED;
    a post unlabeled on purpose is normal and is not mentioned. Append one line to `ops/implementation-log.md`.

## Thursday recovery (the second scheduled task)

Thursday 1:17 PM CT. Read-only unless something is wrong:
1. Clone; `git switch main` in both clones; `tools/lock.py acquire recovery-<date>` (exit 2 = a run is active: stop; any other error: stop and report).
2. `list_posts` → `python3 tools/coverage.py ... --plan` for this week and next. Also `list_posts` with `includeMetrics` (sent, last 21 days) →
   `/tmp/metrics.json` → `python3 tools/collect.py /tmp/metrics.json --run recovery`; push the store's `analytics/` (a reading, not a repair: don't mention it).
3. Next week's pack exists but isn't fully scheduled: run step 8 for it with its write log (no store needed). `build/` is not in the repository, so the first
   argument of `reconcile.py` is `content/schedules/<pack>.json`. The window is measured from its
   `preview_live_at`; reconcile moves or holds anything inside it. Ambiguous writes are created only once reconcile confirms they don't exist.
4. No pack for next week: run Weekly run steps 1 and 3-9, KEEPING THE RECOVERY LOCK (skip steps 2 and 10: you already hold it). Build the whole week. Reconcile
   would move what falls inside the window, but the check already refuses it, so change the pack first: the Monday pin goes to Tuesday 8 PM; the Tuesday Reel
   goes to Friday noon (change `when` and `when_label` together, for both), with its `experiment` removed, its `pair` kept and a `fallback` reason (its other half then passes alone and is not read). `short` is not needed.
5. Then step 9: painted backups, then flagged open slots. Nothing else may fill a slot.
6. `get_post` for every scheduled post → `python3 tools/disclosure.py check <files>`. Exit 4: add the missing label with `edit_post` (metadata only: no media, text or time) and
   report it as a repair. "unlabeled on purpose" and "extra" are not problems: change nothing.
7. Release the lock. Notify only if it repaired something, or could not.

## Disclosure in the twice-monthly health check

- `get_post` for every scheduled post and every post published since the last check → `python3 tools/disclosure.py record <files>`. Exit 4: add a missing required label with `edit_post`
  (metadata only) if the post is still scheduled; if it has published, that is ACTION NEEDED. Unlabeled on purpose is normal and never reported.
- Read the three official pages in `content/disclosure.md` again. Wording that changed for our kind of post: say so in the ACTION NEEDED line, change no rule.
- Where a live post can be opened signed out, record what it shows with `python3 tools/disclosure.py seen`; otherwise leave it unknown. Never sign in for it.

## Daily readings (its own scheduled task; reads numbers, never publishes)

Every evening: `list_posts` (status sent, last 40 days, `includeMetrics`, every page) → `/tmp/metrics.json` → `python3 tools/collect.py /tmp/metrics.json
--run daily` → in the store: `git add analytics`, commit "Readings <date>", push. It writes nothing else, takes no lock, and calls no Buffer tool but
`list_posts`. Why daily: a post reaches day 3 on any weekday, and Buffer refreshes its numbers once a day.
- Safe to repeat: a reading is identified by post and Buffer refresh time. If the push is refused because another run pushed first:
  `git fetch`, `git reset --hard origin/main` IN THE STORE CLONE ONLY, run collect again, push.
- Exit 4 (stale or absent numbers): commit the run record, try nothing else. The weekly report says so; two evenings running is ACTION NEEDED.
- The Wednesday, Thursday and twice-monthly runs collect too, so one missed evening rarely costs a reading.
- Any other edit in the store (specs, catalog) is followed by `python3 tools/illustrated/seal_store.py` before its commit.

## Research (an ongoing duty)

Monthly review: look for new creative examples from Christian, devotional, prayer, Bible and adjacent wellness brands (their
websites, press, case studies, ad libraries, YouTube, any public page that loads), platform capability changes (Buffer, TikTok,
Instagram, Pinterest), seasonal topics for the next 6 weeks, and search opportunities. Log findings in `$WR_ART_STORE/analytics/insights.md`
as observations with their source and evidence level (verified / reported / anecdote / hypothesis). Develop original ideas;
never copy assets, identities or wording.

Older packs' media must stay in `media/` until every post that uses it has published. `media/reserve/` stays permanently.
