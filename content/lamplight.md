# RETIRED 2026-12-25: The Room as drawn scenes (`lamplight-2`)

The owner retired the procedurally drawn window scenes. **The Room** now means the framed-arch layout around an original painting
(`tools/illustrated/layouts.py`). `tools/build.py --check` and `tools/reconcile.py` refuse drawn scenes on every channel. Everything below is history, kept
so older records can be read; it instructs nothing.

---

# The Room (`lamplight-2`): how to make it, check it and run it

The owner approved The Room on 2026-12-15 as a limited challenger, never the default. It appears only as the challenger arm of a
RUNNING experiment in `content/experiments.json` (`pin-paper`, `ig-identity`, `ig-rotation`, `tt-room`), which list it under `lamplight_arms`.
`tools/build.py --check` rejects a lamplight spec anywhere else, and rejects a lamplight-arm post whose media is not one. To roll
back, set the experiment's status to `paused`: every lamplight post then fails the check, and legacy output is untouched.

## The working promise (editorial, never printed as a slogan)

Short prayers for real evenings. Scripture to keep. A place to begin again.

Every piece is complete for a stranger who never opens the caption: they can pray it, keep the line, start writing, or pick the
next reading from the frame itself. Each piece names its occasion, the gift to the reader, the one response it is written to earn
(`desired_response`), and why someone would come back (`why_return`). Ask for one action at most. A printable earns a save; a
blessing earns a send. Grief, anxiety and confession never become engagement prompts.

## The series (templates in `tools/lamplight/family.py`)

| Series | Template | What is on frame 0 |
|---|---|---|
| A prayer for tonight | `tonight` | the moment line, the whole prayer (one phrase marked), one line of Scripture with its reference; `peak` puts the release line large |
| Keep a line | `keep` | one short verse, large; a fine line travels under the phrase to reread. No word ever fades |
| Back to the page | `back` | a large question, one verified guide line, one next step; the window below with the story's detail |
| One sentence before bed (Reflect) | `reflect` | the Dusk notebook page with the sentence starter or one question largest; the empty line is the invitation |
| Words to send | `send` | who it is for, the whole blessing, the reference; no promotional ending |
| Pins | `pin_plan`, `pin_steps`, `pin_prayer`, `pin_choose` | light paper with a small arch: a plan's real rows, the first sentence and the steps, a whole prayer with Scripture set apart, a choice between routes |

The window belongs to the story: a detail from the moment on the sill or beside it (`props`: `chair`, `coldcup`, `cup2`, `keys`,
`book`, `lamp`), plus time (`dusk`, `night`, `dawn`, `predawn`), `scene` (`lake`, `path`, `village`), `weather` (`rain`,
`snow`) and the arch's size and place. Two posts in a row never share the same scene, time and distance; a new tint on the same
lake is not a new picture. All art is original and procedural; no stock, clip art, photos, AI imagery or devotional clichés.

## A spec (inside the pack's `"lamplight": [...]` list; a post's `media` is the spec `id`)

Fields: `id`, `template`, `place` (`tt`, `ig` or `pin`), the template's text fields, `verify` for Scripture, `guide` and `link`,
`caption`, `alt_desc` (one plain sentence describing the picture), `alt` (built as the description plus every rendered string,
in reading order), pins also `title`, `board` and `tracked_link`, videos `seconds` and `music` (`still`, `morning` or
`reflect`). The post repeats the spec's checked `caption`, `alt`, `title` and `board` exactly.

**Sources.** `sources` is the source record: one entry `{path, kind}` per rendered field. Kinds are:

- `scripture`: exact WEB, a complete selection.
- `reference`: must equal the verified passage.
- `guide`: an exact substring of the guide's text.
- `guide_title`: the "Go deeper" name.
- `plan`: day numbers and ordered readings against `content/plans.json`.
- `plan_fact`: recomputed from the plan.
- `original`: Worship Room's own words, never attributed to a guide.

**Claims.** `claims` lists every unquoted caption sentence that is not a guide sentence or a rendered line. The text is exact; a
`fact` key makes the check recompute it.

`content/plans.json` comes from `python3 tools/lamplight/plans.py`, which re-parses the printable guide's text and proves that
every Bible chapter appears exactly once. Prayers are short, humble and promise no outcome.

**Read time.** About 18–30 essential words for a 10–11 s video. The check models a comfortable read at 180 words a minute, plus
1.5 s to orient and a 1 s pause, against the video's length. If the words don't fit, cut them, choose a shorter complete passage,
or lengthen the video (10–15 s). Never cut Scripture mid-sentence.

## Checks (all run by `tools/build.py --check` for every lamplight spec)

`tools/lamplight/sources.py` runs the structured source record. Every rendered field must be covered, and a declared path that
resolves to nothing fails. It also enforces the brand's prohibited terms in every nested field, the caption's required line and
3–4 hashtags (TikTok and Instagram), alt text with no internal field labels or doubled punctuation, and the link, plus a tracked
link carrying `utm_content` = the post id for pins.

`tests/test_lamplight.py` holds failing fixtures for:

- a swapped plan day
- a wrong reference with the right verse text
- a missing source record
- a declared path that resolves to nothing
- an altered caption claim or plan fact
- a prohibited term in a nested field
- the read-time budget
- the experiment gate
- the review window
- the W53 year boundary
- rollback

## QA (step 6 of the weekly run, for lamplight renders)

1. **Frames.** Run `python3 tools/lamplight/qa.py media/<pack> /tmp/qa`. It samples each encoded video at 0, 0.5, 1.5 and 3 s,
   the underline and writing-line transitions, the midpoint and the last frame, all at 270 px. It also measures the loop
   boundary, which must not exceed the largest step inside the video. Look at every sheet; the sampled frames are a sample.
2. **Placement views.** Look at every pin at 236 px and full size, and at the cover in the 3:4 grid crop. A simulated crop is
   not the cover the platform ends up choosing; lamplight sets `thumbnail_ms` 0, so any frame works.
3. **Audio.** Use the light mix: the original motif at -20 LUFS, true peak at most -3 dBTP, a seamless second loop, eased
   Reflect attack. GeneralUser GS (License v2.0) covers its use; the motif and arrangements are original. Nobody in this
   pipeline can listen, so report audio as numbers. If audio fails a check, use the existing cleared `tools/music.py` track for
   that post and say so. Never change the treatment mid-test.

## Privacy

The 14-piece pilot, the review page, private analytics and competitive screenshots stay out of this repo and out of GitHub Pages.
Only posts newly made for an eligible experiment slot are rendered here, and only after their pack passes the check.
