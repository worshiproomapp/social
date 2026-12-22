# Illustrated (`illustrated-1`): painted masters with Worship Room's own words

OFF by default (`content/illustrated.json` → `"enabled": false`). Nothing in a weekly pack changes while it is off: a pack
without an `illustrated` list builds byte-identically, and a pack that has one fails `--check` with "not active".

## What it is

50 paintings generated with AI (ChatGPT image generation, for Worship Room) and 50 soundtrack mixes, each painting used
many times with **new** words: a hook, a short prayer, reflection or guide-sourced instruction, an optional exact-WEB verse,
and a close. Motion is limited to the painting's own light (a warm pool at its lamp, sun or window, from the catalog's
`motion.focus`) and the hand-drawn underline. No particles, overlays or procedural drawing over the paintings.

Three compositions from one spec (`tools/illustrated/compose.py`):

- **TikTok** (1080×1920, 13 s): the painting across the top, fading into ink, then words. This is the supplied films' geometry.
- **Instagram** (1080×1920, 13 s): its own opening line, with the painting framed and inset. Everything sits inside the
  profile grid's 3:4 crop, and the bottom stays clear for the Reels caption overlay.
- **Pinterest** (1000×1500 PNG): a keyword title, a useful body (a prayer or guide text) and an optional verse. It carries
  the IPTC DigitalSourceType for AI-generated media in XMP.

Wide (5:4) and tall (9:16) paintings both work. Tall paintings are fit by width with an edge fade on TikTok and Pinterest,
and cropped to their top square in the Instagram frame.

## Status (AP-2026-12-15)

Approved by the owner on 2026-12-15:

- 49 paintings, each with its rotation rule. Feed is held; Toast runs on Tuesdays only (Central time).
- The narrow exception, the disclosure approach and private storage.
- The Instagram experiment. On 2026-12-21 the owner replaced `ig-painted` (against the old look, from Jan 25) with
  `ig-identity` (against The Room, four weeks from Jan 4). Later that day he approved
  `ig-rotation`, which keeps two painted Reels a week from Feb 1 with no end date. Every approval, restriction and safeguard
  above stays.

The switch stays OFF until `ig-identity`'s `starts_after` holds at a Wednesday build (CLAUDE.md step 4). That build turns it on
in the same commit.

## Activation and monitoring

- **Activation:** CLAUDE.md step 4. The art store must attach and verify (`tools/illustrated/verify_store.py`), and the whole
  mixed pack must pass `--check`.
- **Monitoring:** `content/experiments.json` → `ig-identity.monitoring`.
  - An isolated objection to AI imagery is logged in `ops/ai-feedback.md` (date, post id, a paraphrase; never a handle, name or
    quote), investigated, and the test continues.
  - The test pauses for: recurring objections (2+ people during the test, or 3+ in 7 days); an objection that draws clear
    agreement; any platform restriction; a disclosure failure; or a credible trust concern.
  - Pausing means no new painted Reels and the owner told at once. Already-scheduled painted Reels are pulled only for a
    disclosure failure, a platform restriction or a credible trust concern.

## Where the art lives

The art lives in a private store outside this repo, named by `WR_ART_STORE`. It holds `masters/`, `audio/`, `fonts/`,
`catalog/scenes.json`, `register/provenance.json`, `specs/` (reviewed specs ready to use) and `SHA256SUMS`. It is the PRIVATE
repository `worshiproomapp/social-art`, cloned to /home/claude/art by the weekly run. The register holds one record per painting: hashes, the prompt and its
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
- **Live gate:** the switch is on, the store's hashes match, the painting is eligible (above), and the post sits in a
  RUNNING experiment's `illustrated_arms` on its own channel.
- **Pinterest disclosure:** a Pin description must carry the line in `content/illustrated.json` `disclosure.fallback_line`,
  because Buffer has no AI flag for Pinterest.

## When a slot can't be filled

1. Try other suitable guides for the slot's topic.
2. Then care paintings, if the topic is a care topic and the post will be care-reviewed.
3. If still nothing, the slot becomes a current-look post with no experiment tag, the pack's `short` says why, and that
   week's pair is left out of the read.

Spacing, seasons and holds are never relaxed to fill a slot.

## Selection (`tools/illustrated/select.py`)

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

## Rollback

Set `"enabled": false`. Then mark any unpublished illustrated items `pulled` in `content/schedules/<pack>.json` and delete
those Buffer posts by their recorded ids. Reconcile never recreates a pulled post. The weekly run builds the current look the
next Wednesday. Nothing else changes.
