# Worship Room creative playbook

The look is the brand: the app's own galaxy, parchment leaves with deckled edges, Lora with one italic emphasis, the
hand-drawn First Light ink, small tracked labels, the script wordmark. Nothing else: no emoji, icons, stock photos, AI imagery,
new colors or decorative effects (the one exception is the approved
painted family in `content/illustrated.md`, which has its own look and rules). Diversity comes from composition, hierarchy, pacing and motion, never from new ornaments.
Every format must pass the same test: would it look at home inside the Worship Room app?

## Principles (apply to every format)

1. **Payoff first.** The thing worth seeing (the verse, the answer, the plan) is readable on frame 0. Viewers decide in
   about 2 seconds; our current-system videos lost them at 1.5–3.0 s before the verse appeared.
2. **One motion.** Each piece has a single purposeful movement (an underline drawing, a light sweep, ticks being inked,
   words softening). Never stacked effects.
3. **Loop-clean.** Short pieces end where they began, so a replay is seamless.
4. **Written for one person.** Headlines speak to someone in a moment ("a verse for the middle of the night"), never to an
   audience. Calm, no hype, no urgency, no bait.
5. **Text from our sources.** Verses in exact WEB wording; context and answers from `content/guides-text/`; prayers in
   Worship Room's own humble words.

## The format families

| Family | What it is | Status | Where |
|---|---|---|---|
| **Payoff-first verse** (signature series) | Headline + the whole verse on a parchment card from frame 0; the key phrase gets the hand-drawn underline; 8–12 s; loops | LIVE from Dec 14 (`tt-system` payoff arm, all Instagram Reels, reserve) | `tools/formats.py` (tt, ig, pin) |
| Current system | Hook screen, card reveal, line-by-line verse, end card; 19–37 s | Control arm of `tt-system`, 1 a week | `tools/render.py` videos |
| **Cinematic Scripture** | The verse set large on the night sky, no card; one phrase in warm First Light; a single slow light sweep | Prototype (lab) | `tools/lab.py` cinematic |
| **Memorize** | The verse on a card; a few words soften to faint ink, one at a time, then all return. "Say it along." Never a test, no scores | Prototype (lab) | `tools/lab.py` memorize |
| **Reading-plan preview** | The first week of a plan as a parchment ledger; each day gets an inked tick | Prototype (lab); first use: January Bible-in-a-year | `tools/lab.py` plan |
| Plain-answer card | A two-line answer from the guide on the card, the verse beneath | Planned (payoff variant) | answer page today |
| Guided prayer | Three short lines of Worship Room's own prayer, each held long enough to pray, over the night sky | Idea | |
| Journaling prompt | One question on the card with ruled lines beneath ("Write one sentence"), the verse that prompted it above | Idea | |
| Editorial story | A carousel or 20–30 s piece that explains one passage's context (from the guide), chapter-and-verse | Idea (after feed posts return) | |
| Feature preview | A careful look at a real, shipped Worship Room screen (Daily Hub verse, a reading plan day), labeled "coming mid-2027" | Idea; needs a screen capture source and must never show unshipped features or features we don't mention (see brand rules) | |
| Peaceful audiovisual | 30–60 s of the galaxy drifting with one verse and the original piano, for sleep topics | Idea (needs an ear: see Audio) | |

Precedence (resolved 2026-12-14): this rule wins over any roadmap row; a new family or format never enters a live pack as a
standalone "trial". A new family enters packs only as an experiment arm on its channel, after `tt-system` (or the channel's running experiment)
concludes, and only once its prototype has passed QA below. Order of trial: plan preview (January, Pinterest + TikTok),
memorize (TikTok), cinematic (Instagram), then the ideas.

### The Room (`lamplight-2`): an experiment arm only

An arched window onto an original illustrated landscape, a detail from the moment on the sill, and the words for the moment on the
wall: the moment line, the whole prayer or line, one line of Scripture to keep. Light-paper pins show the whole useful thing. Built
by `tools/lamplight/`; specs, sources and QA in `content/lamplight.md`. It appears only in a RUNNING experiment's lamplight arm
(`pin-paper`, `ig-room`, `tt-room`); `tools/build.py --check` rejects it anywhere else. The private pilot stays private.

## QA at phone size (every render, every pack)

For each video pull frames at 0 s, 1.5 s, the midpoint and the last frame; for each image the full PNG. Look at them scaled
to 360 px wide (roughly a phone held in the hand). Check:
- Readability: verse, headline and footer readable at 360 px; nothing under ~12 px equivalent (footer is 38 px on 1080).
- Safe zones: TikTok and Reels keep text inside x 90–930, y 236–1500 (captions and buttons cover the rest). Instagram also
  keeps the card inside the 3:4 profile-grid crop (y 240–1680). Pinterest: nothing within 70 px of an edge.
- The key-phrase underline is visible and sits under the right words on every line it spans.
- References correct and present; "Go deeper" names a real guide; wordmark on one line.
- Continuity: frame 0 and the last frame match closely enough that the loop doesn't jump.
- Composition: no large dead area; the card sized to its words (short verses render larger automatically).
Anything off is fixed in the renderer, not patched per post.

## Audio

Music is original: `tools/music.py` plays three short pieces (D warm, F slow night, G open) on GeneralUser GS (piano, warm
pad, strings) with reverb, normalized to -17 LUFS. License: "use without restriction for your own music creation, private
or commercial", and its samples allow "full use in music production"; the author notes he can't certify every sample's
origin, and no claim has been made since 2000 (`assets/soundfont/LICENSE.txt`, verified against the published license
2026-12-07). Fonts are SIL OFL 1.1. If ever needed, a fully CC0 instrument set (for example VCSL) is the fallback.
Limit: no one in this pipeline can hear the music. Levels, length and fades are measured; feel is not. Trending sounds
can't be attached through Buffer.
