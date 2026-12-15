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

## Where the art lives

The art lives in a private store outside this repo, named by `WR_ART_STORE`. It holds `masters/`, `audio/`, `fonts/`,
`catalog/scenes.json` and `register/provenance.json`. The register holds one record per painting: hashes, the prompt and its
source file, generator, C2PA presence, soundtrack and credit, and review state. Masters never enter this repo, `media/` or
Pages. Only finished renders of approved posts are published, like every other post.

## Spec fields (`illustrated`, a list in a template-4 pack)

`id`, `art_id`, `track` (the scene id whose mix to use: a soundtrack can be reassigned, and its credit goes with it),
`guide`, `purpose`, optional `desired_response`, `return_of` (the spec it revisits), `care_reviewed` (required for care
paintings), `occasion_window` [from, to] (required for occasion paintings), and `source_flags` / `flags_cleared` (when
adapting a supplied draft).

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
- **Live gate:** the switch is on, the store's hashes match, the painting is approved by both reviews (`review.claude ==
  pass` and `review.owner == approved`), and the post sits in a RUNNING experiment's `illustrated_arms` on its own channel.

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
`metadata.tiktok.isAiGenerated` and Instagram `metadata.instagram.isAiGenerated`. Pinterest has no Buffer flag.

## Rollback

Set `"enabled": false`. Then mark any unpublished illustrated items `pulled` in `content/schedules/<pack>.json` and delete
those Buffer posts by their recorded ids. Reconcile never recreates a pulled post. The weekly run builds the current look the
next Wednesday. Nothing else changes.
