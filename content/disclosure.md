# AI disclosure: decided per post, per platform

Owner's decision, 2026-12-29. It replaces the blanket label. Aim: every required disclosure, no unnecessary one, and never a false word about
how the work is made. `tools/disclosure.py` applies the rule; the facts it reads are in the private store, `register/disclosure.json`.

| A finished post has | TikTok and Instagram | Pinterest |
|---|---|---|
| A painting that reads as a painting, with recorded instruments or field recordings | no label | no line |
| A painting that could pass for a photo at phone size | native AI label | no line |
| AI-generated audio (music or nature) | native AI label | - |
| A painting or soundtrack nobody has reviewed | native AI label | no line |
| The other half of a matched test pair that needs the label | native AI label | - |

- **Never by hand.** The build writes `ai_label` and `ai_label_why` on every item; a pack may not set them. Send exactly that value, `true` or `false`,
  never leave it out (`tools/reconcile.py` prints it under `ai_label`).
- **Unlabeled on purpose is normal,** never an emergency. A post that NEEDS the label and lacks it is: fix it with `edit_post` if it is still
  scheduled; if it has published, tell the owner first thing (the label can only be added by hand on the platform).
- **Captions and descriptions carry no AI line.** They are for the message. (Where a network needs a disclosure and has no label setting, the line is
  "Illustration made with AI.")
- **A platform's own label stands.** Never remove it, appeal it because it is unwelcome, or change a file to avoid it.
- **Provenance stays true.** Masters keep their signed credentials. Pins and videos carry the IPTC source note "composite with AI media".
  Never strip it. Never call the art hand-painted, or AI-generated audio recorded. If someone asks, say plainly that AI is used.
- **New paintings and sounds** get an entry in `register/disclosure.json` when they are added: look at the painting at phone size, 360 px wide, in every layout
  it is used in, and record how the sound was really made. In doubt, it needs the label. Only the owner moves a painting from "could pass for a photo" to painted.

## Why (official pages, read 2026-12-29)

- **Meta** requires disclosure for photorealistic images or video and realistic-sounding audio made with AI, and lists images that look like paintings as exempt.
  It says nothing about instrumental music, so AI-generated music keeps the label.
  https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media/
- **TikTok** requires it for realistic-looking scenes or people, and says none is needed for artistic styles; its definition of artistic styles names
  paintings. Its help page also asks for a label on realistic audio, so AI-generated audio keeps it. Labeling fully AI-made content is encouraged, not required.
  https://www.tiktok.com/safety/en/policies-and-engagement/integrity-authenticity
- **Pinterest** adds its own label from metadata, its detection, or what the owner says. No rule asking creators to disclose on ordinary Pins was found, so no line is
  written, also not for a painting that could pass for a photo. The IPTC note always stays in the file.
  https://help.pinterest.com/en/article/gen-ai-labels

The twice-monthly health check reads the three pages again. If the wording changed, treat affected posts as needing the label and tell the owner.

## Watching the effect

The private log `analytics/disclosures.csv` keeps three facts apart, because they can differ:

- **intended**: what our rule decided. **submitted**: what Buffer says it sent. Both come from `python3 tools/disclosure.py record <get_post answers>`.
- **visible**: what a viewer could see on the live post, whoever put it there. Only `python3 tools/disclosure.py seen <post id> yes|no|unknown "<who added it, how it was viewed>"`
  sets it, after looking. If the page can't be opened, or hides labels from a signed-out visitor, it stays `unknown`. Never infer it from the other two.

`tools/weekly.py` reports results by each of the three. The groups differ in painting, sound and day: never call a gap an effect of the label.
