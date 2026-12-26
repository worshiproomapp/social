# Worship Room creative playbook

The look is an original painting with a few honest words (owner's decision 2026-12-25). Light, depth, real objects, rooms people
recognize, music and restraint. The benchmarks are the Daily Hub paintings and Collection 2.0. Every post must pass one test: would
someone stop for the picture, stay for the sentence, and feel a little less alone afterwards?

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
Reels uses at least three jobs (two while a paired test runs: each pair shares one). No channel runs the same job twice in a row.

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

**Closings.** Vary them: a prayer line, a line to send, a quiet permission, or nothing. No closing formula repeats within two weeks on a
channel. Drop hashtags that only decorate.

## Principles (apply to every format)

1. **Everything is there on frame 0**: the painting, the opening line, the whole thought. Words never move.
2. **The painting moves, barely.** Its own light breathes; its own water stirs. Nothing is added on top.
3. **The loop is invisible.** Thirteen seconds that end where they began, sound included.
4. **Written for one person.** Headlines speak to someone in a moment ("a verse for the middle of the night"), never to an
   audience. Calm, no hype, no urgency, no bait.
5. **Text from our sources.** Verses in exact WEB wording; context and answers from `content/guides-text/`; prayers in
   Worship Room's own humble words.

## The four layouts (`tools/illustrated/layouts.py`)

| Layout | What it is | Best for | Where |
|---|---|---|---|
| **Room** | The painting in a framed arch, words above and below | prayers, a short scene, a permission | TikTok, Instagram (`ig-layout` arm) |
| **Immersive** | The painting fills the screen, a soft shade behind the words | few words, a strong single subject, water and sky | TikTok, Instagram (`ig-layout` arm) |
| **Daily** | The painting above a quiet reading field, words on the left | Scripture with a line of response | TikTok; Instagram backups only while the test runs |
| **Pinterest editorial** | The painting above one complete useful page on cream | prayers, verse by verse, plans, methods | Pinterest |

Variety comes from the paintings, the subject, the layout and the music, never from new decoration. In any two weeks, side by side:
no two neighbors with the same kind of place, the same dominant color or the same music. If a painting's subject sits under the words, change
the crop (`at`, `zoom`) or the painting, never the shade. Retired looks (star field, cards, drawn scenes) and lab formats don't return.

**Story** (TikTok test `tt-story`, owner's approval 2026-12-25): two or three full-screen paintings, 18 s. Each scene is one line of a true-to-life
moment, the last holds the prayer. Speak to the viewer ("She calls before you finish breakfast"), never as someone who doesn't exist. Every
painting counts as used. Ideas for later, outside every test: a listening minute of natural sound, a printable from a pin.

## QA at phone size (every render, every pack)

For each video pull frames at 0 s, 1.5 s, the midpoint and the last frame; for each image the full PNG. Look at them scaled
to 360 px wide (roughly a phone held in the hand). Check:
- Readability: every word readable at 360 px over the brightest part of the painting behind it.
- The painting: its main subject is uncovered and whole; the crop looks chosen, not cut.
- Safe zones: TikTok and Reels keep the words inside x 90–930 (Reels 950), y 250–1566. Only the wordmark sits lower; a long caption may cover it. Instagram also
  keeps the words inside the 3:4 profile-grid crop (y 240–1680). Pinterest: nothing within 70 px of an edge.
- References correct and present; wordmark on one line.
- Continuity: frame 0 and the last frame match closely enough that the loop doesn't jump.
- Composition: no large dead area.
Anything off is fixed in the renderer, not patched per post.

## Audio

Each painting has its own mix in the private store; any track may be paired with any painting that shares its light (day or night). The
register records who made it, its hash, its rights basis and any credit. The planner rests a melody family 10 days per channel and avoids
the same kind of sound twice running. Films are leveled to about -18.5 LUFS with peaks under -1.5 dBFS. Soundtracks are cut as
loops and play without any fade; `tools/illustrated/audio_qa.py` measures loudness, a phone speaker, mono, silence, early fades, clipping and the loop's seam. **Nobody in this pipeline can hear**: say what was measured, and let the owner judge the feel.

Wanted next, in this order: warm acoustic guitar and strings, cinematic ambient, soft electronic, natural sound alone (rain, water, fire,
birdsong, wind), orchestral warmth, gently uplifting instrumentals, and near silence. Today's library is mostly piano and harp.

Rules: instrumental only, no imitation of a song or artist, rights checked at the primary source before use and written in the register, no
downloads from libraries or new accounts without the owner. Buffer cannot attach TikTok sounds, and Instagram's library only works through a
Facebook-linked connection the account doesn't have, so music is always inside the video.
