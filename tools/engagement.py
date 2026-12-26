"""Every post has one objective and at most one ask (content/engagement.md). Checked by tools/build.py from pack 2027-W01.

Fields on a post:
  objective  what the post is for, one of OBJECTIVES
  cta        the one thing it asks, one of CTAS ("none" is a full choice)
  cta_text   the exact words of the ask, as they stand in the caption or on screen (required unless cta is none)
  opening    the shape of the first line, one of OPENINGS
  emotion    the feeling it meets, in a word or two ("waiting", "gratitude")
"""
import datetime as dt, difflib, glob, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROM = dt.date(2027, 1, 4)
OBJECTIVES = ('connect', 'watch', 'save', 'share', 'comment', 'follow', 'profile', 'visit', 'signup')
CTAS = ('none', 'save', 'send', 'answer', 'answer-privately', 'follow', 'visit')
OPENINGS = ('situation', 'question', 'permission', 'scene', 'statement', 'search')
# which asks can serve an objective; the ask is always optional
FITS = dict(connect=('none', 'answer-privately'), watch=('none',), save=('none', 'save'), share=('none', 'send'), comment=('answer',), follow=('follow', 'none'), profile=('none', 'visit'), visit=('none', 'visit'), signup=('visit',))
ASKS = [('save', r'\bsave (this|it|these)\b|\bkeep this (one|prayer|post)\b|\bbookmark\b|\bpin this\b'), ('send', r'\bsend (this|it|them this|these)\b|\bshare (this|it|with)\b|\brepost\b|\bpass (this|it) (on|along)\b|\bforward (this|it)\b|\b(text|show|give) (this|it) to\b'),
        ('answer', r'\btell us\b|\bin the comments\b|\bcomment\b|\bleave (a|one) (word|line|comment)\b|\blet us know\b|\btell me\b|\bdrop (a|one) (heart|word|line|comment|emoji|note)\b|\b(share|drop|write|put) (your|an?|one) [^.?!\n]{0,40}\b(below|here)\b'), ('follow', r'\bfollow (us|worship room|along|for)\b|\bgive us a follow\b')]
BAIT = [(r'\bsay amen\b', 'asks people to say Amen'), (r'\b(download|get|try) the app\b|\blink in bio\b', 'points to something that is not open yet'), (r'\bdouble[- ]tap\b', 'asks for a tap'), (r'\b(drop|say|write) an? (“|")?amen\b', 'asks people to post Amen'), (r'\bcomment (“|")?amen\b|\btype (“|")?amen\b|\bamen if\b', 'asks people to comment Amen'), (r'\btag (someone|a friend|three|your|the)\b', 'asks people to tag others'), (r"\bdon[’']t scroll\b|\bstop scrolling\b|\bkeep scrolling\b", 'tells people not to scroll'),
        (r'\bif you (love|believe in|trust) (god|jesus)\b[^.]*\b(share|like|comment|follow)\b|\bshare if\b|\blike if\b', 'uses faith to ask for a reaction'), (r'\bgod (told|sent|put) (you|this)\b|\bthis (is|was) (meant|a sign) for you\b|\bnot an accident\b', 'claims a divine sign'),
        (r'\bbefore it[’\']s too late\b|\blast chance\b|\bonly today\b', 'invents urgency')]
TENDER = {'bible-verses-about-grief', 'prayer-for-grief', 'prayer-for-healing', 'bible-verses-about-healing'}


def asks_in(text):
    return [k for k, rx in ASKS if re.search(rx, text or '', re.I)]


def errors(pack, specs=None, tender=()):
    """tender: ids of posts that show a care painting. They never ask for public engagement."""
    out, last = [], {}
    hist = history(pack.get('pack'))
    for p in sorted(pack['posts'], key=lambda p: p['when']):
        when = dt.datetime.fromisoformat(p['when'])
        if when.date() < FROM or pack.get('reserve') or p.get('pulled'): continue
        t = p.get('id') or p['media']; s = (specs or {}).get(p['media'], ''); cap = p.get('caption', ''); blob = s + '\n' + cap
        for rx, why in BAIT:
            if re.search(rx, blob, re.I): out.append(f'{t}: {why}')
        miss = [k for k in ('objective', 'cta', 'opening', 'emotion') if not p.get(k)]
        if miss: out.append(f"{t}: missing {', '.join(miss)} (content/engagement.md)"); continue
        if p['objective'] not in OBJECTIVES or p['cta'] not in CTAS or p['opening'] not in OPENINGS: out.append(f'{t}: unknown objective, cta or opening'); continue
        if p['cta'] not in FITS[p['objective']]: out.append(f"{t}: the ask \"{p['cta']}\" does not serve the objective \"{p['objective']}\"")
        found = asks_in(blob)
        if p['cta'] == 'none':
            if found: out.append(f"{t}: says cta none but asks to {'/'.join(found)}")
            if p.get('cta_text'): out.append(f'{t}: cta none carries no cta_text')
        else:
            if not p.get('cta_text') or p['cta_text'] not in blob.replace('|', ' '): out.append(f"{t}: cta_text must be the exact words of the ask, on screen or in the caption")
            if [k for k in found if k != p['cta']]: out.append(f"{t}: more than one ask ({'/'.join(sorted(set(found) | {p['cta']}))})")
            if t in tender or p['link'].rstrip('/').split('/')[-1] in TENDER: out.append(f'{t}: grief and care posts ask for nothing')
            if p['objective'] in ('visit', 'signup', 'profile') and p['channel'] != 'pinterest': out.append(f'{t}: captions on {p["channel"]} are not clickable; do not make a visit the objective before the bio links and the site are ready')
            for w, txt in hist.get(p['channel'], []) + last.get(p['channel'], []):
                if abs((when - w).days) < 28 and difflib.SequenceMatcher(None, txt.lower(), p['cta_text'].lower()).ratio() > .8: out.append(f'{t}: the ask repeats one from {w.date()} on {p["channel"]}'); break
            last.setdefault(p['channel'], []).append((when, p['cta_text']))
    for ch in {p['channel'] for p in pack['posts']}:
        ps = sorted((p for p in pack['posts'] if p['channel'] == ch and p.get('cta') and dt.datetime.fromisoformat(p['when']).date() >= FROM), key=lambda p: p['when'])
        if len(ps) >= 3 and sum(p['cta'] in ('none', 'answer-privately') for p in ps) * 3 < len(ps): out.append(f'{ch}: at least one post in three asks for nothing in public')
    return out


def history(me):
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json') or os.path.basename(f)[:-5] == me: continue
        for p in json.load(open(f)):
            if p.get('cta_text') and not p.get('pulled') and str(p.get('when'))[:4] != 'YYYY': out.setdefault(p['channel'], []).append((dt.datetime.fromisoformat(p['when']), p['cta_text']))
    return out
