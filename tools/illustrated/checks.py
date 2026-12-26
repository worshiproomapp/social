"""Checks for illustrated specs and posts. Every rule here is additive to tools/build.py's existing checks, never a substitute.

A spec is one painting used once, with words per placement:
  {id, art_id, track, guide, purpose, desired_response, care_reviewed?, manual_pick?, flags_cleared?, source_concept?,
   tt|ig|pin: {label, hook|title, body, body_kind ('prayer'|'reflection'|'instruction'), close?, verse?: {text, ref, verify}},
   posts: {tt|ig|pin: {caption, alt, title?, board?}}}
"""
import datetime as dt, json, os, re, sys, difflib, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from web import passage  # noqa: E402  (the repo's WEB/USFX source of truth)

ROOT = os.path.dirname(os.path.dirname(HERE))
GUIDES = {g['url'].rstrip('/').split('/')[-1] for g in json.load(open(os.path.join(ROOT, 'content', 'guides.json')))}
BOARDS = {'Prayers', 'Bible Verses for Hard Days', 'Bible Study & Reading Plans'}
WPM_WORDS = 34
PASSAGE_WINDOW = 42                     # 13 s at 180 wpm with 1.5 s to orient and 1 s of quiet
BOOK = {'Psalm': 'PSA', 'Psalms': 'PSA', 'Proverbs': 'PRO', 'Isaiah': 'ISA', 'Jeremiah': 'JER', 'Lamentations': 'LAM', 'Matthew': 'MAT',
        'Mark': 'MRK', 'Luke': 'LUK', 'John': 'JHN', 'Romans': 'ROM', '1 Corinthians': '1CO', '2 Corinthians': '2CO', 'Galatians': 'GAL',
        'Ephesians': 'EPH', 'Philippians': 'PHP', 'Colossians': 'COL', 'Hebrews': 'HEB', 'James': 'JAS', '1 Peter': '1PE', '1 John': '1JN',
        'Genesis': 'GEN', 'Exodus': 'EXO', 'Deuteronomy': 'DEU', 'Joshua': 'JOS', 'Zephaniah': 'ZEP', 'Numbers': 'NUM', 'Leviticus': 'LEV', 'Judges': 'JDG', 'Ruth': 'RUT', '1 Samuel': '1SA', '2 Samuel': '2SA', '1 Kings': '1KI', '2 Kings': '2KI', '1 Chronicles': '1CH', '2 Chronicles': '2CH',
        'Nehemiah': 'NEH', 'Job': 'JOB', 'Ecclesiastes': 'ECC', 'Song of Solomon': 'SNG', 'Ezekiel': 'EZK', 'Daniel': 'DAN', 'Hosea': 'HOS', 'Joel': 'JOL', 'Amos': 'AMO', 'Jonah': 'JON', 'Habakkuk': 'HAB', 'Zechariah': 'ZEC', 'Malachi': 'MAL',
        'Acts': 'ACT', '1 Thessalonians': '1TH', '2 Thessalonians': '2TH', '1 Timothy': '1TI', '2 Timothy': '2TI', 'Titus': 'TIT', '2 Peter': '2PE', '2 John': '2JN', '3 John': '3JN', 'Jude': 'JUD', 'Micah': 'MIC', 'Nahum': 'NAM', 'Revelation': 'REV'}


def banned():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build
    return build.BANNED


def normal(text):
    return ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKD', text or '').lower()))


def ref_to_verify(ref):
    m = re.fullmatch(r'(.+?) (\d+):(\d+)(?:[–-](\d+))?', ref.strip())
    if not m or m.group(1) not in BOOK: return None
    return [BOOK[m.group(1)], int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))]


def disclosure_line():
    """The words used where no native AI label can be sent (content/illustrated.json disclosure.fallback_line)."""
    import json, os
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'content', 'illustrated.json')))
    return (cfg.get('disclosure') or {}).get('fallback_line')


def caption_refs(text):
    """Every Scripture reference written in a caption or title (e.g. "Psalm 27:14", "1 John 4:9", "Psalm 23:1-3"), as verify
    lists. Quoting a verse in a caption is a use of it, so these count for the 42-day rule and the WEB quote check."""
    names = '|'.join(sorted((re.escape(b) for b in BOOK), key=len, reverse=True))
    out = []
    for m in re.finditer(r'(?<![\w])(' + names + r') (\d+):(\d+)(?:[–-](\d+))?', text or ''):
        out.append([BOOK[m.group(1)], int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))])
    return out


def spec_verses(spec, place=None):
    """All verses a spec uses on one placement (or all): its on-screen verse plus every reference in its caption and title."""
    out = []
    for pl in ([place] if place else ['tt', 'ig', 'pin']):
        w = spec.get(pl) or {}
        if w.get('verse') and ref_to_verify(w['verse'].get('ref', '')): out.append(ref_to_verify(w['verse']['ref']))
        if w.get('body_ref') and ref_to_verify(w['body_ref']): out.append(ref_to_verify(w['body_ref']))
        for f in w.get('scenes') or []:
            if f.get('body_ref') and ref_to_verify(f['body_ref']): out.append(ref_to_verify(f['body_ref']))
        if w.get('verify'): out.append(list(w['verify']))
        out += [v for v in (ref_to_verify(r[1]) for r in w.get('rows', []) if r[0] == 'ref') if v]
        post = (spec.get('posts') or {}).get(pl) or {}
        out += caption_refs(post.get('caption', '')) + caption_refs(post.get('title') or '')
    return out


def fields_of(w):
    """The text blocks of a placement: itself, or each scene of a story."""
    return w['scenes'] if w.get('scenes') else [w]


def words_allowed(seconds=13):
    """180 words a minute with 1.5 s to orient and 1 s of quiet: 34 words in 13 s, 50 in 18 s."""
    return round(WPM_WORDS * (seconds - 2.5) / 10.5)


def screen_text(w):
    return ' '.join(' '.join(x for x in [f.get('label'), f.get('hook') or f.get('title'), f.get('body'), f.get('close'), (f.get('verse') or {}).get('text'), (f.get('verse') or {}).get('ref'), f.get('body_ref')] if x and x.strip()) for f in fields_of(w))


def story_errors(tag, w):
    sc = w.get('scenes') or []; errs = []; sec = w.get('seconds', 13)
    if not 2 <= len(sc) <= 3: return [f'{tag}: a story has two or three scenes']
    if len({s.get('art_id') for s in sc}) != len(sc): errs.append(f'{tag}: a painting appears twice in the story')
    cuts = [0] + [s.get('until') or 0 for s in sc[:-1]] + [sec]
    for i, s in enumerate(sc):
        n = len(' '.join(x for x in (s.get('label'), s.get('hook'), s.get('body'), s.get('close')) if x).replace('|', ' ').split()); have = cuts[i + 1] - cuts[i] - (1.2 if i else 0)
        if have * 3.6 < n: errs.append(f'{tag}: scene {i + 1} shows {n} words in {have:.1f} s; give it more time or cut words')
        if not s.get('hook'): errs.append(f'{tag}: scene {i + 1} needs its own line')
    return errs


def verse_errors(tag, v):
    errs = []
    want = ref_to_verify(v.get('ref', ''))
    if not want: return [f'{tag}: verse reference "{v.get("ref")}" not understood (Book C:V or C:V–W)']
    if v.get('verify') and list(v['verify']) != want: errs.append(f'{tag}: verse verify {v["verify"]} != reference {v["ref"]}')
    src = passage(*want)
    have = v.get('text', '')
    if v.get('excerpt'):
        if normal(have) not in normal(src): errs.append(f'{tag}: excerpt is not a contiguous part of {v["ref"]} (WEB): {have}')
    elif normal(have) != normal(src):
        errs.append(f'{tag}: verse text != WEB {v["ref"]}\n   have: {have}\n   WEB:  {src}')
    return errs


def row_errors(tag, w, guide):
    """Pinterest rows: a paragraph is Scripture (its passage is in `verify` or a `ref` row) or the linked guide's own words; a verse
    row quotes Scripture and explains it in the guide's words; a table cell with a number must be in the guide. Tips are ours."""
    import build
    vs = [w['verify']] if w.get('verify') else []
    vs += [v for v in (ref_to_verify(r[1]) for r in w.get('rows', []) if r[0] == 'ref') if v]
    web = normal(' '.join(passage(*v) for v in vs)); f = os.path.join(ROOT, 'content', 'guides-text', f'{guide}.txt')
    gt = open(f).read() if os.path.exists(f) else ''; flat = re.sub(r'\W+', '', gt).lower(); errs = []
    for r in w.get('rows', []):
        if r[0] == 'p' and not (web and normal(r[1]) in web) and build.unsourced(r[1], gt): errs.append(f'{tag}: not Scripture and not in the linked guide: "{r[1][:70]}"')
        if r[0] == 'v':
            if normal(r[1]) not in web: errs.append(f'{tag}: verse row is not WEB text of its passage: "{r[1][:70]}"')
            if build.unsourced(r[2], gt): errs.append(f'{tag}: explanation not in the linked guide: "{r[2][:70]}"')
        if r[0] == 't':
            for c in r[2:4]:
                if re.search(r'\d', c) and re.sub(r'\W+', '', c).lower() not in flat: errs.append(f'{tag}: table cell not in the linked guide: "{c}"')
        if r[0] not in ('p', 'v', 't', 'ref', 'tip'): errs.append(f'{tag}: unknown row kind {r[0]}')
    return errs


def strip_credit(text, credit):
    return (text or '').replace(credit or '\0', '').strip()


def copy_issues(c, seen):
    """The supplied similarity rule (hook/body/caption, media, passage), credits removed before comparing."""
    issues = set()
    for k in ['hook', 'body', 'caption']:
        x = normal(c.get(k, ''))
        if not x: continue
        for old in seen:
            y = normal(old.get(k, ''))
            if not y: continue
            if x == y: issues.add('repeat ' + k); break
            if difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() >= .86 or (min(len(x), len(y)) > 40 and (x in y or y in x)):
                issues.add('near ' + k); break
    for old in seen:
        if c.get('media_sha') and c['media_sha'] == old.get('media_sha'): issues.add('repeat media')
        if c.get('passage') and c['passage'] == old.get('passage'): issues.add('passage used before')
    return sorted(issues)


def spec_errors(store, spec, *, history=(), when=None, draft=False):
    """All checks for one spec. `history`: earlier accepted/reserved posts as {hook, body, caption, passage, when}.
    `draft=True` allows paintings whose owner approval is still pending (private review only)."""
    tag = spec.get('id', '?'); errs = []
    art, track = spec.get('art_id'), spec.get('track')
    scene = store.scenes.get(art)
    if not scene: return [f'{tag}: unknown painting {art}']
    if track not in store.tracks and any(spec.get(p) for p in ('tt', 'ig')): errs.append(f'{tag}: unknown soundtrack {track}')
    if not draft and track in store.tracks:
        for p in ('tt', 'ig'):
            why = spec.get(p) and not spec.get('published') and store.track_blocked(track, spec[p].get('seconds', 13))
            if why: errs.append(f'{tag}/{p}: soundtrack {track} cannot be used ({why})')
    rv = (store.register.get(art) or {}).get('review', {})
    from illustrated.eligibility import eligible
    rot = (store.register.get(art) or {}).get('rotation') or {}
    from illustrated.timeline import spec_arts
    arts = list(dict.fromkeys(a for p in ('tt', 'ig', 'pin') if spec.get(p) for a in spec_arts(spec, p))) or [art]
    care = any((store.scenes.get(a) or {}).get('care') or ((store.register.get(a) or {}).get('rotation') or {}).get('mode') == 'care' for a in arts) or rot.get('care')
    if care and not spec.get('care_reviewed'): errs.append(f'{tag}: {art} is a care painting; set care_reviewed after reading every line aloud')
    for a in arts:
        ok, why = eligible(store, a, when, None, care_ok=bool(spec.get('care_reviewed')), manual=bool(spec.get('manual_pick')), draft=draft, beside=arts)
        if not ok: errs.append(f'{tag}: {why}')
    for f in spec.get('source_flags', []):
        if f not in spec.get('flags_cleared', []): errs.append(f'{tag}: supplied draft flag not cleared: {f}')
    credit = store.credit(track) if track in store.tracks else None
    places = [p for p in ('tt', 'ig', 'pin') if spec.get(p)]
    if not places: errs.append(f'{tag}: no placement')
    rules = banned()
    for p in places:
        w = spec[p]; t = f'{tag}/{p}'
        if w.get('layout') == 'story': errs += story_errors(t, w)
        for f in w.get('scenes') or []:
            if f.get('body') and f.get('body_kind') not in ('prayer', 'reflection', 'scripture'): errs.append(f'{t}: every scene body needs body_kind prayer, reflection or scripture')
            if f.get('body_kind') == 'scripture': errs += verse_errors(t, dict(text=f['body'], ref=f.get('body_ref'), excerpt=f.get('excerpt')))
        if w.get('body') and w.get('body_kind') not in ('prayer', 'reflection', 'instruction', 'scripture'):
            errs.append(f'{t}: body_kind must be prayer, reflection, instruction or scripture (scripture needs body_ref)')
        if w.get('body_kind') == 'scripture': errs += verse_errors(t, dict(text=w['body'], ref=w.get('body_ref'), excerpt=w.get('excerpt')))
        if p == 'pin' and w.get('rows'): errs += row_errors(t, w, spec.get('guide'))
        if w.get('verse'): errs += verse_errors(t, w['verse'])
        if w.get('body_kind') == 'instruction' and spec.get('guide') in GUIDES:
            import build
            gt = open(os.path.join(ROOT, 'content', 'guides-text', spec['guide'] + '.txt')).read()
            for b in build.unsourced(w['body'], gt): errs.append(f'{t}: instruction not in the linked guide (use the guide\'s own words): "{b}"')
        screen = ' '.join([x for x in [w.get('label'), w.get('hook') or w.get('title'), w.get('body'), w.get('close'), (w.get('verse') or {}).get('text'), (w.get('verse') or {}).get('ref'), w.get('body_ref')] if x] + [' '.join(r[1:4]) for r in w.get('rows', []) if isinstance(r[1], str) and r[0] != 'p'] + [r[1] for r in w.get('rows', []) if r[0] == 'p']).replace('|', ' ')
        if w.get('scenes'): screen = screen_text(w).replace('|', ' ')
        sec = w.get('seconds', 13)
        if p != 'pin' and len(screen.split()) > words_allowed(sec): errs.append(f'{t}: {len(screen.split())} words on screen; {sec} s holds about {words_allowed(sec)}')
        post = (spec.get('posts') or {}).get(p) or {}
        cap = post.get('caption', '')
        blob = screen + ' ' + cap + ' ' + post.get('title', '') + ' ' + post.get('alt', '')
        for rx, why, cs in rules:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f'{t}: breaks rule: {why}')
        if (screen + ' ' + cap + ' ' + (post.get('title') or '')).count('!') > 1:   # the alt text repeats the screen; it is not counted again
            errs.append(f'{t}: more than one exclamation point')
        if not post.get('alt'): errs.append(f'{t}: missing alt text')
        if p in ('tt', 'ig'):
            if not cap: errs.append(f'{t}: missing caption')
            if f'worshiproom.com/guides/{spec.get("guide")}' not in cap: errs.append(f'{t}: caption must include the guide path worshiproom.com/guides/{spec.get("guide")}')
            if 'Worship Room' not in cap: errs.append(f'{t}: caption must say "from Worship Room"')
            if credit and credit not in cap: errs.append(f'{t}: the soundtrack needs its credit in the caption: "{credit}"')
            if len(cap) > 2200: errs.append(f'{t}: caption over 2,200 characters')
            if len(re.findall(r'#\w+', cap)) > 5: errs.append(f'{t}: more than 5 hashtags')
        else:
            if not post.get('title') or len(post['title']) > 100: errs.append(f'{t}: Pinterest title missing or over 100 characters')
            if not cap or len(cap) > 500: errs.append(f'{t}: Pinterest description missing or over 500 characters')
            if post.get('board') not in BOARDS: errs.append(f'{t}: board must be one of {sorted(BOARDS)}')
            line = disclosure_line()   # Pinterest has no Buffer AI flag: an honest line in the description, always
            if line and line not in cap: errs.append(f'{t}: Pinterest description must carry the disclosure line "{line}"')
    if 'tt' in places and 'ig' in places:
        a, b = (fields_of(spec[k])[0] for k in ('tt', 'ig'))
        if normal(a.get('hook')) == normal(b.get('hook')): errs.append(f'{tag}: Instagram needs its own opening line (same hook as TikTok)')
        ca, cb = (spec.get('posts') or {}).get('tt', {}).get('caption'), (spec.get('posts') or {}).get('ig', {}).get('caption')
        if ca and cb and difflib.SequenceMatcher(None, normal(ca), normal(cb)).ratio() > .8: errs.append(f'{tag}: Instagram caption too close to the TikTok caption')
    for p in places:
        w = spec[p]; post = (spec.get('posts') or {}).get(p) or {}
        first = fields_of(w)[0]
        mine = dict(hook=first.get('hook') or w.get('title'), body=first.get('body'), caption=strip_credit(post.get('caption'), credit),
                    passage=(w.get('verse') or {}).get('ref'))
        same_place = [h for h in history if h.get('place', p) == p and h.get('spec') != tag]
        for i in copy_issues(mine, same_place):
            if i != 'passage used before': errs.append(f'{tag}/{p}: {i} against earlier writing')
        if mine['passage'] and when:  # the 6-week passage rule covers every channel, not only this placement
            d = dt.date.fromisoformat(when[:10])
            recent = [h for h in history if h.get('spec') != tag and h.get('passage') == mine['passage'] and h.get('when')
                      and abs((d - dt.date.fromisoformat(h['when'][:10])).days) < PASSAGE_WINDOW]
            if recent: errs.append(f'{tag}/{p}: {mine["passage"]} was used within 6 weeks ({recent[0]["when"][:10]}, {recent[0].get("channel") or recent[0].get("place")})')
    return errs


def repo_history(root, exclude=None):
    """History from committed schedules (content/schedules/*.json), excluding the pack being built. Used by the build check."""
    import glob
    rows = []
    for f in sorted(glob.glob(os.path.join(root, 'content', 'schedules', '*.json'))):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        name = os.path.basename(f)[:-5]
        if name == exclude: continue
        for r in json.load(open(f)):
            if r.get('pulled'): continue
            rows.append(dict(channel=r.get('channel'), when=r.get('when'), art_id=r.get('art_id'), guide=r.get('guide'),
                             family=r.get('family'), passage=r.get('passage'), hook=r.get('hook'), caption=r.get('caption'),
                             place={'tiktok': 'tt', 'instagram': 'ig', 'pinterest': 'pin'}.get(r.get('channel')), spec=r.get('id')))
    return rows

