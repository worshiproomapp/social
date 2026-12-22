# Worship Room creative playbook

The look is the brand: the app's own galaxy, parchment leaves with deckled edges, Lora with one italic emphasis, the
hand-drawn First Light ink, small tracked labels, the script wordmark. Nothing else: no emoji, icons, stock photos, AI imagery,
new colors or decorative effects (the one exception is the approved
painted family in `content/illustrated.md`, which has its own look and rules). Diversity comes from composition, hierarchy, pacing and motion, never from new ornaments.
Every format must pass the same test: would it look at home inside the Worship Room app?

## The writing standard (2026-12-21, every new post on every channel)

The words decide whether a post is kept. The look only earns them a second. Before a spec is written, answer four questions; if
one has no honest answer, change the idea.

1. **Who is this for, tonight?** One person in one moment, narrow enough to recognize: "when you’re too tired to pray", not
   "rest". If the moment could sit on any Christian account, it is too broad.
2. **What do they have when it ends?** A prayer they can pray as written, a line to keep, a sentence to send, a question to
   answer, one step to take. It is complete on screen, with no caption, link or app.
3. **What would they do with it, unasked?** Save, send, answer privately, or just breathe. Name that one thing in
   `desired_response` and write toward it. Only name it on screen when it is part of the gift.
4. **Why this post and not last week's?** A new moment or a new kind of help, never a new verse in the same sentence.

**The jobs** (`job`): `prayer` (for one specific situation), `scripture` (a passage that meets a named struggle), `send`
(words for someone else), `prompt` (one question worth writing about), `reconnect` (one practical way back to God), `evening`
(a quiet moment, no task), `moment` (naming a feeling honestly: worry, waiting, loneliness, gratitude, hope). A week of four
Reels uses at least three jobs. No channel runs the same job twice in a row.

**Series** give people a reason to come back: A prayer for tonight, Words to send, One sentence before bed, Back to the page,
Keep a line. Same label and shape each time, always a new moment.
The craft review and the moments to draw on are in `content/improvement.md`.

**Opening lines.** Say the moment plainly. Vary the shape across a week: a situation, a question they are already asking, a
permission, an object or a scene. Not two posts in a week with the same shape.

**Captions.** Open inside the moment, the way a person would describe it, not with "What does the Bible
say about…". Pinterest titles stay search phrases, because people search there. Two to five short sentences, the verse with its
reference when there is one, then the guide line. Work a search phrase in only where it reads naturally.

**Asking.** At most one ask, and many posts have none. Never "comment amen", "tag someone", "share if you believe", "don’t
scroll past", a promise of blessing, or guilt about faith, prayer or reading. Grief, fear and confession are never prompts for
public comments: invite a private answer.

**Read it aloud** before rendering. Would a kind person say this to someone they love? Cut any line that sounds like a poster,
any second adjective, any sentence that explains the one before it.

TikTok and Pinterest keep their formats and tests; this standard changes only what their new posts say, equally in every arm.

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
(`pin-paper`, `ig-identity`, `tt-room`); `tools/build.py --check` rejects it anywhere else. The private pilot stays private.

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
