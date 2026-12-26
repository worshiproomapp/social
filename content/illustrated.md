# Painted posts (`painted-2`): original paintings with Worship Room's own words

The permanent look on every channel since 2026-12-26 (owner's decision 2026-12-25). `content/illustrated.json` is on; a run also needs the
private store (`WR_ART_STORE`).

## What it is

53 paintings (52 approved, Feed held) made with ChatGPT for Worship Room, each with a soundtrack: 50 from the first collection
(AP-2026-12-15) and Collection 2.0 (AP-2026-12-25): **Crossing** (First Crossing, cold weather only: Dec 1 to Feb 28), **Kingfisher** (Small
Stillness) and **PlaceKept** (A Place Kept). Each is used many times with new words. Layouts and what they are for: `content/playbook.md`.

`tools/illustrated/layouts.py` renders all four. Crops, wall tint, light and water regions, and the kind of place come from the store's
`catalog/compositions.json`; a spec may override `at`, `zoom`, `arch`, `ah`, `tint` or `motion`. The build check runs the real composer, so words that don't
fit fail before anything renders. `tools/illustrated/compose.py` (illustrated-1) is history.

## Disclosure and rights

TikTok and Instagram: the native AI label (`isAiGenerated`), always. Pinterest: the description line plus IPTC metadata in the PNG. The words are
ours; never call the art or music human-made. Rights basis for paintings and Collection 2.0 music: OpenAI's Terms of Use (effective
2026-01-01, read 2026-12-25) assign output to the account owner and don't restrict commercial use; output may not be unique. Recorded per item in
the register. Not legal advice; re-check before any paid promotion.

## Watching the reaction

An isolated objection to AI art is logged in `ops/ai-feedback.md` (date, post id, a paraphrase; never a handle, name or quote). Tell the
owner at once, and hold new painted posts for his answer, on: recurring objections (3+ in 7 days), an objection that draws clear
agreement, a platform restriction, a label that didn't show, or a credible trust concern. Don't replace held posts with an older look.

## Where the art lives

The art lives in a private store outside this repo, named by `WR_ART_STORE`. It holds `masters/`, `audio/`, `fonts/`,
`catalog/scenes.json`, `register/provenance.json`, `specs/` (reviewed specs ready to use) and `SHA256SUMS`. It is the PRIVATE
repository `worshiproomapp/social-art`, cloned by the weekly run (find it by its git remote). The register holds one record per painting: hashes, the prompt and its
source file, generator, C2PA presence, soundtrack and credit, and review state. Masters never enter this repo, `media/` or
Pages. Only finished renders of approved posts are published, like every other post.

## Spec fields (`illustrated`, a list in a template-4 pack)

`id`, `art_id`, `track` (the scene id whose mix to use: a soundtrack can be reassigned, and its credit goes with it),
`guide`, `purpose`, optional `desired_response`, `return_of` (the spec it revisits), `care_reviewed` (required for care
paintings), `manual_pick` (required, with `care_reviewed`, for a manual-only painting), and `source_flags` / `flags_cleared`
(when adapting a supplied draft).

## Eligibility: one rule (`tools/illustrated/eligibility.py`)

The selector and the build gate call the same function, so no path skips it. A painting is usable at an instant only if:

- both reviews approved it, and it isn't on hold (a hold binds even private drafts);
- its rotation mode in the register allows it: `auto`; `care` (care topics, care-reviewed spec); `manual` (never picked
  automatically); or `excluded`;
- its season or weekday rule covers the post's local date in America/Chicago. Seasons can be fixed (they may wrap the new
  year), Easter-relative or Advent-relative, with optional per-channel windows. Toast is Tuesday-only.

An occasion painting without a rule is ineligible (fail closed). Date-specific copy is checked too: an occasion word
(Christmas, Easter, back to school…) outside its window, or a weekday name that isn't the post's own Central-time weekday,
is refused.

## Spacing against the real timeline (`tools/illustrated/timeline.py`)

The final dated build checks each illustrated post against:

- every committed pack, including future packs (reservations), honoring pulls;
- reserve posts already used;
- the current pack's own posts, legacy ones included.

It uses the final spec, so swaps are checked: the melody family follows the track actually used, and Scripture covers the
on-screen verse plus every reference in the caption and title, matched by overlapping verses. A spec used on several
channels with the same verse must keep those posts 42 days apart, so give each channel its own passage.

Per placement (`tt`, `ig`, `pin`):

- `label` and `hook` (pins: `title`).
- `body` with `body_kind`: `prayer`, `reflection` or `instruction`. An instruction must use the linked guide's own words.
- optional `close`.
- optional `verse` {`text`, `ref`, `excerpt`?}: exact WEB, or a contiguous excerpt marked `excerpt: true`.

`posts.<placement>` holds `caption`, `alt`, and, for Pinterest, `title` and `board`.

## Checks (`tools/illustrated/checks.py`, run by `build.py --check` and the draft runner)

- **Scripture:** exact WEB, contiguous excerpts only, and no passage repeated within 6 weeks on any channel.
- **Brand and copy:** brand rules (build.BANNED), at most one "!", at most 34 words on screen for 13 s, a measured fit (words
  that don't fit are a hold, never squeezed), and alt text on every post.
- **Captions:** TikTok and Instagram captions carry the guide path, "Worship Room" and the soundtrack credit (the 11
  dawn-chorus mixes). Instagram needs its own opening line, and its caption must be ≤80% similar to TikTok's.
- **Sensitive paintings:** care paintings need `care_reviewed`, occasion paintings need a window, and supplied-draft flags
  must be cleared.
- **No repeats:** hooks, bodies, captions and media are compared against history.
- **Live gate:** the switch is on, the files used match their hashes, the painting is eligible, the layout exists for that channel, and in a
  running layout test the arm is the layout.
- **Pinterest disclosure:** a Pin description must carry the line in `content/illustrated.json` `disclosure.fallback_line`,
  because Buffer has no AI flag for Pinterest.

## When a slot can't be filled

1. Another eligible painting (the planner does this by itself).
2. Care paintings, only for a care topic, with a care-reviewed spec.
3. An approved painted backup (`content/reserve.json`; `tools/coverage.py --plan`).
4. An open slot, listed in `ops/open-slots.json` and reported. Spacing, seasons and holds are never relaxed, and no older look fills in.

## Selection (`tools/illustrated/plan_week.py`; `select.py` holds the older single-slot picker)

`pick()` chooses assets for a slot, never words. It keeps these gaps:

- the same painting: 35 days on one channel, 5 days across channels;
- the same guide: 14 days on one channel;
- the same melody family: 10 days on one channel;
- the same passage: 42 days on any channel.

Occasion paintings only run inside their window, and care paintings only when the topic allows. It fails closed on missing
history and refuses any network not enabled in `content/networks.json` (all future networks are off).

## Private review (works with the switch off)

```
python3 tools/illustrated/draft.py <specs.json> --out <dir outside the repo> --store <private store>
```

It writes renders, `draft-schedule.json` (ids start with `draft-`, status `PRIVATE_DRAFT`) and `checks.json`, and refuses
any output path inside the repository.

## Scheduling

The same duplicate-safe loop (CLAUDE.md step 8). Illustrated items carry `ai_generated: true`: set TikTok
`metadata.tiktok.isAiGenerated` and Instagram `metadata.instagram.isAiGenerated`. Pinterest has no Buffer flag, so the description
carries the disclosure line. After the first painted Reel publishes, confirm that `get_post` shows the flag and the label shows on
mobile. If either is missing, stop and tell the owner.

## Pausing

To stop: set `content/illustrated.json` `"enabled": false` in one commit and tell the owner. The next build then refuses every new post (nothing older
takes the slots). Posts already in Buffer keep their recorded ids; pull them only for a missing AI label, a platform restriction or a credible
trust concern, and reconcile never recreates a pulled post.


## Added 2026-12-25 (evening)

- **Stories:** `tt` block with `layout: "story"`, `seconds: 18` and `scenes`. Eligibility, care, companions and the 35-day and 5-day rests apply to every painting in it.
- **Tracks without a painting, rests and repairs** live in the store's `catalog/tracks.json`; measured checks in `register/audio-qa.json`
  (refresh with `python3 tools/illustrated/audio_qa.py --store --write` after any new or changed track).
- **Rollback:** the state before this change is commit `ee94f7e` here and `a3db570` in the art store. To undo one part: set a track or painting back to its earlier state, or set
  `tt-story` to `paused`. Files and history are never deleted.
