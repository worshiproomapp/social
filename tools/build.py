"""Build a content pack (weekly: pack id "YYYY-Www", ISO week of the posts; older packs used "YYYY-MM").

    python3 tools/build.py content/packs/2026-12.json            # check + render everything
    python3 tools/build.py content/packs/2026-12.json --check    # checks only (fast)

Outputs:
    media/<month>/<id>.mp4 | .png      committed and served by GitHub Pages
    previews/<month>/index.html        review page, committed and served by Pages (uses the media/ URLs)
    build/<month>/schedule.json        posts with resolved media URLs, tracked links and alt text, ready for Buffer
"""
import json, os, re, subprocess, sys, html, shutil
from urllib.parse import urlencode
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from web import passage

MEDIA_BASE = 'https://worshiproomapp.github.io/social/media/'
GUIDES = json.load(open(os.path.join(ROOT, 'content', 'guides.json')))
GUIDE_URLS = {g['url'] for g in GUIDES}
PREVIEW_BASE = 'https://worshiproomapp.github.io/social/previews/'
PURPOSES = ('discover', 'save', 'visit')  # reach new people · be saved/shared · send someone to the guide
# optional, internal: the one response a post is written to earn (2026-12-14); never shown publicly, never required
DESIRED = ('finish', 'replay', 'like', 'save', 'send', 'answer', 'answer-privately', 'follow', 'visit')
CH = {'tiktok': 'tt', 'instagram': 'ig', 'pinterest': 'pin'}
PLACE = {'tiktok': 'tt', 'instagram': 'ig', 'pinterest': 'pin'}   # payoff render per channel
CADENCE = json.load(open(os.path.join(ROOT, 'content', 'cadence.json')))
REGISTRY = json.load(open(os.path.join(ROOT, 'content', 'experiments.json')))


def guide_slug(url):
    return url.rstrip('/').rsplit('/', 1)[-1] or 'home'


def guide_text(url):
    p = os.path.join(ROOT, 'content', 'guides-text', guide_slug(url) + '.txt')
    return open(p).read() if os.path.exists(p) else ''


def utm(link, channel, month, post_id, topic):
    """Tracked link: utm_source=<platform>, utm_medium=social, utm_campaign=<month>-pack, utm_content=<post id>, utm_term=<guide>."""
    q = urlencode({'utm_source': channel, 'utm_medium': 'social', 'utm_campaign': f'{month}-pack',
                   'utm_content': post_id, 'utm_term': topic})
    return link + ('&' if '?' in link else '?') + q


def soft(s):
    return re.sub(r'\s+', ' ', s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')).strip().lower()


def unsourced(text, source):
    """Clauses of `text` that do not appear in the guide text. Context and answers must come from our own guides."""
    src = soft(source)
    bad = []
    for clause in re.split(r'(?<=[.!?:;])\s+|\s+[—–]\s+', soft(text)):
        c = clause.strip(' "\'.,;:!?')
        if len(c.split()) >= 4 and c not in src: bad.append(clause)
    return bad

# Content rules (see CLAUDE.md). Case-insensitive regexes that must never appear in public text.
BANNED = [  # (regex, reason, case_sensitive)
    (r'\bWEB\b|World English Bible', 'translation label', True),
    (r'\bchallenges?\b', 'Challenges feature', False), (r'\bmeditat', 'Meditate feature', False),
    (r'local support|celebrate recovery|counselor|counseling|therap', 'counseling/local support', False),
    (r'prayer ai', '"prayer AI"', False), (r'\b(?:add|invite|find|connect with|follow) (?:your |new )?friends\b|\bfriends? (?:feature|list|requests?)\b|\bmessaging\b|\bdirect messages?\b', 'friends/messaging feature (a friend in the ordinary sense is fine)', False),
    (r'admin@', 'admin email', False), (r'\bcure[sd]?\b|guarantee', 'promises', False),
    (r'(?:\bapp\b|worship room)[^.\n]{0,40}\bfree\b(?! to start)|\bfree app\b', 'blanket "free" (say "free to start")', False),
    (r'colour|behaviour|favour|honour|centre\b|realis|organis|recognis|apologis|travell|judgement', 'British spelling', False),
    (r'\bEric\b|Champlin', 'founder name', True),
]


def norm(s):
    return re.sub(r'[\s“”"]+', ' ', s).strip()


MAX_PER_WEEK = {ch: c['per_week'] for ch, c in CADENCE['channels'].items()}  # per channel per ISO week (content/cadence.json)
GUIDE_GAP_DAYS = 14   # the same guide on the same channel at most once per 14 days


def cadence_errors(pack):
    """Weekly volume and topic spacing, counting posts already committed in content/schedules/ from other packs."""
    import datetime as dt, glob as _glob
    me = pack.get('pack') or pack.get('month')
    if str(me).startswith('YYYY') or pack.get('reserve'): return []  # placeholder dates (shape example, standby reserve)
    own = os.path.join(ROOT, 'content', 'schedules', f'{me}.json')  # a post the owner pulled no longer occupies its week
    pulled = {p['id'] for p in json.load(open(own)) if p.get('pulled')} if os.path.exists(own) else set()
    posts = [(p['channel'], dt.datetime.fromisoformat(p['when']), guide_slug(p['link']), p.get('id', '?')) for p in pack['posts'] if p.get('id') not in pulled]
    other = []
    for f in _glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        if os.path.basename(f)[:-5] in (me, 'reserve'): continue
        for p in json.load(open(f)):
            if p.get('pulled'): continue
            other.append((p['channel'], dt.datetime.fromisoformat(p['when']), p.get('guide') or guide_slug(p['link']), p.get('id', '?')))
    errs, allp = [], posts + other
    weeks = {}
    for ch, w, g, i in allp: weeks.setdefault((ch, w.isocalendar()[:2]), []).append(i)
    for ch, w, g, i in posts:
        n = len(weeks[(ch, w.isocalendar()[:2])])
        cap = MAX_PER_WEEK.get(ch, 5)
        if n > cap: errs.append(f'{i}: {ch} has {n} posts in ISO week {w.isocalendar()[1]} (max {cap})')
        if w.date().isoformat() >= LOOK.get('painted_only_from', '9999'):
            clash = [i2 for ch2, w2, g2, i2 in allp if i2 != i and ch2 == ch and abs((w2 - w).total_seconds()) < 12 * 3600]
            if clash: errs.append(f'{i}: {ch} already has {clash[0]} in that slot (a reserved or scheduled post is never doubled)')
        for ch2, w2, g2, i2 in allp:
            if i2 != i and ch2 == ch and g2 == g and abs((w2 - w).total_seconds()) < GUIDE_GAP_DAYS * 86400:
                errs.append(f'{i}: {ch} already links {g} on {w2.date()} ({i2}); keep {GUIDE_GAP_DAYS}+ days between'); break
    return sorted(set(errs))


HOLDS_FILE = os.path.join(ROOT, 'content', 'holds.json')


def hold_errors(pack):
    """Guides and passages held (content/holds.json) for Reels already written for a coming pack. A hold ends when its own
    pack is committed: from then on the ordinary spacing rules see the real posts. Template-4 packs only."""
    import datetime as dt
    me = pack.get('pack') or pack.get('month')
    if pack.get('template', 1) < 4 or str(me).startswith('YYYY') or pack.get('reserve') or not os.path.exists(HOLDS_FILE): return []
    from illustrated.timeline import rows_for, SCRIPTURE
    packs = os.path.join(ROOT, 'content', 'packs')
    holds = [h for h in json.load(open(HOLDS_FILE))['holds'] if h['pack'] != me and not os.path.exists(os.path.join(packs, h['pack'] + '.json'))]
    errs, now = [], os.path.exists(os.path.join(ROOT, 'content', 'schedules', f'{me}.json')) and {x['id'] for x in json.load(open(os.path.join(ROOT, 'content', 'schedules', f'{me}.json'))) if x.get('buffer_id') or x.get('pulled')} or set()
    for r in rows_for(pack):
        if r['id'] in now: continue   # already in Buffer (or pulled) before the hold: never re-judged
        for h in holds:
            gap = abs((dt.date.fromisoformat(h['date']) - r['when'].date()).days)
            if h['channel'] == r['channel'] and h['guide'] == r['guide'] and gap < GUIDE_GAP_DAYS:
                errs.append(f"{r['id']}: guide {r['guide']} is held for {h['pack']} on {h['channel']} ({h['date']}); choose another guide (content/holds.json)")
            if r['verses'] & {tuple(v) for v in h['verses']} and gap < SCRIPTURE:
                errs.append(f"{r['id']}: its passage is held for {h['pack']} ({h['date']}); choose another passage (content/holds.json)")
    return sorted(set(errs))


REVIEW_DAYS = CADENCE.get('veto_days', 5)
ALLOW = CADENCE.get('build_allowance_hours', 3)


def review_window_errors(pack):
    """The owner's review window, as planned: a post not yet in Buffer must publish at least veto_days full days plus
    build_allowance_hours (render, QA, a rebuild, push, Pages) after this check runs. Posts already scheduled, pulled, or in
    the past are not re-judged. The binding check comes later: tools/reconcile.py measures from the time the previews were
    actually live (preview_live_at in the pack's write log) and moves or holds anything that falls inside."""
    import datetime as dt
    me = pack.get('pack') or pack.get('month')
    if str(me).startswith('YYYY') or pack.get('reserve'): return []
    now = dt.datetime.fromisoformat(os.environ['BUILD_NOW']) if os.environ.get('BUILD_NOW') else dt.datetime.now(dt.timezone.utc)
    own = os.path.join(ROOT, 'content', 'schedules', f'{me}.json')
    known = {x['id'] for x in json.load(open(own)) if x.get('buffer_id') or x.get('pulled')} if os.path.exists(own) else set()
    errs = []
    for p in pack['posts']:
        w = dt.datetime.fromisoformat(p['when'])
        if p.get('id') in known or w < now: continue
        if w < now + dt.timedelta(days=REVIEW_DAYS, hours=ALLOW):
            errs.append(f"{p.get('id')}: {p['when']} is inside the {REVIEW_DAYS}-day review window (earliest {(now + dt.timedelta(days=REVIEW_DAYS, hours=ALLOW)).isoformat(timespec='minutes')}); move it later")
    return errs


def lamplight_errors(pack, exps_running):
    """The Room (lamplight-2) is opt-in: its media may appear only in a RUNNING experiment's lamplight arm on its own channel,
    every spec passes the structured source check and the read-time budget, and the post carries the spec's own copy."""
    LL = {s['id']: s for s in pack.get('lamplight', [])}
    if not LL: return []
    import lamplight.sources as LS, lamplight.readtime as LRT
    errs = []
    for s in LL.values():
        if s.get('place') not in ('tt', 'ig', 'pin'): errs.append(f"{s['id']}: lamplight place must be tt, ig or pin"); continue
        if s.get('template') not in LS.TEXT_FIELDS: errs.append(f"{s['id']}: unknown lamplight template {s.get('template')}"); continue
        for ok, code, where, d in LS.check(s):
            if not ok: errs.append(f"{s['id']}: source check {code} at {where}: {d}")
        if not LRT.fits(s): errs.append(f"{s['id']}: read time {LRT.needed(s):.1f} s exceeds its {s.get('seconds')} s; cut words or lengthen")
    lam_arms = {name: set(e.get('lamplight_arms', [])) for name, e in exps_running.items()}
    for p in pack['posts']:
        x = p.get('experiment') or {}; tag = p.get('id', p['media'])
        if p['media'] in LL:
            s = LL[p['media']]
            if PLACE[p['channel']] != s.get('place'): errs.append(f"{tag}: lamplight spec {s['id']} is for {s.get('place')}, not {p['channel']}")
            if x.get('name') not in lam_arms or x.get('arm') not in lam_arms[x['name']]:
                errs.append(f"{tag}: lamplight media may appear only in a RUNNING experiment's lamplight arm (got {x or 'no experiment'})")
            for k in ('caption', 'alt', 'title', 'board'):
                if s.get(k) and p.get(k) != s[k]: errs.append(f"{tag}: post {k} must equal its lamplight spec's checked {k}")
            if p.get('creative_version') and p['creative_version'] != 'lamplight-2': errs.append(f"{tag}: creative_version must be lamplight-2")
        elif x.get('name') in lam_arms and x.get('arm') in lam_arms[x['name']]:
            errs.append(f"{tag}: arm {x['arm']} of {x['name']} is the lamplight arm but its media is not a lamplight spec")
    return errs


def weekday_plan_errors(pack, exps_running):
    """An experiment with a weekday_plan and a start_week (e.g. ig-painted) keeps each arm on its planned weekdays (Central
    time), week by week in plan order, with at most the planned number of posts per arm, and only inside its weeks. Nothing
    happens for packs whose posts belong to no such experiment."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    errs, count = [], {}
    names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    for p in pack['posts']:
        x = p.get('experiment') or {}; e = exps_running.get(x.get('name'))
        if not e or not e.get('weekday_plan') or not e.get('start_week'): continue
        plan = e['weekday_plan']; y, w = e['start_week'].split('-W')
        monday = dt.date.fromisocalendar(int(y), int(w), 1)
        day = dt.datetime.fromisoformat(p['when']).astimezone(ZoneInfo(plan.get('tz', 'America/Chicago'))).date()
        i = (day - monday).days // 7; tag = p.get('id', p['media'])
        if i >= 0 and plan.get('repeat'): i_plan = i % len(plan['order'])   # an open-ended rotation repeats its balanced weeks
        else: i_plan = i
        if i < 0 or i_plan >= len(plan['order']): errs.append(f"{tag}: {x['name']} runs {len(plan['order'])} weeks from {e['start_week']}; {day} is outside them"); continue
        allowed = plan[plan['order'][i_plan]].get(x.get('arm'), [])
        if names[day.weekday()] not in allowed:
            errs.append(f"{tag}: {x['name']} week {i + 1} puts {x.get('arm')} on {'/'.join(allowed)} (Central time), not {names[day.weekday()]}")
        k = (x['name'], i, x.get('arm')); count[k] = count.get(k, 0) + 1
        if count[k] > len(allowed): errs.append(f"{tag}: {x['name']} week {i + 1} has more {x.get('arm')} posts than its plan ({len(allowed)})")
    return errs


def pairing_errors(pack, exps_running):
    """A two-system experiment with `pairing` (ig-identity) compares like with like: each pair is one post per arm with the same
    theme, job, purpose and desired_response, on different guides. With `replaces_default`, every other post on that channel in
    the pack must say why it is a `fallback` (the old look is an emergency fallback, never a regular slot)."""
    errs = []
    for name, e in exps_running.items():
        if e.get('pairing'):
            pairs, fields = {}, e['pairing']['fields']
            for p in pack['posts']:
                if (p.get('experiment') or {}).get('name') != name: continue
                tag = p.get('id', p['media'])
                miss = [k for k in ['pair'] + fields if not p.get(k)]
                if miss: errs.append(f"{tag}: {name} posts need {', '.join(miss)}"); continue
                pairs.setdefault(p['pair'], []).append(p)
            for k, ps in pairs.items():
                arms = sorted(p['experiment']['arm'] for p in ps)
                if len(ps) == 1 and any(q.get('pair') == k and q.get('fallback') and not q.get('experiment') for q in pack['posts']): continue   # its other half moved off its test day
                if len(ps) == 1 and (pack.get('short') or {}).get(e['channel']): continue   # a half pair is allowed only when the pack says why; it stays out of the read
                if arms != sorted(e['arms']): errs.append(f"{name} pair {k}: needs exactly one post per arm, has {arms}"); continue
                for f in fields:
                    if len({p[f] for p in ps}) > 1: errs.append(f"{name} pair {k}: {f} differs between the arms ({' / '.join(str(p[f]) for p in ps)})")
                if len({p['link'] for p in ps}) < 2: errs.append(f"{name} pair {k}: the two posts need different guides")
        if e.get('replaces_default') and e.get('start_week'):
            import datetime as dt
            y, w = e['start_week'].split('-W'); first = dt.date.fromisocalendar(int(y), int(w), 1)
            wp = e.get('weekday_plan') or {}
            last = dt.date.max if wp.get('repeat') else first + dt.timedelta(weeks=len(wp.get('order', [1])))
            for p in pack['posts']:
                if not first <= dt.datetime.fromisoformat(p['when']).date() < last: continue   # only its own weeks
                if p['channel'] != e['channel'] or (p.get('experiment') or {}).get('name') == name: continue
                if not str(p.get('fallback') or '').strip():
                    errs.append(f"{p.get('id', p['media'])}: while {name} runs, a {e['channel']} post outside it is an emergency fallback and must say why (\"fallback\": \"<reason>\")")
    return errs


LOOK = CADENCE.get('look') or {}


def retired_look(item):
    """True for anything that is not an approved painting from the switch date on (owner's decision 2026-12-25). One rule for
    packs, the backup set, schedules and recovery: the galaxy look and the drawn (lamplight) scenes have no way back in."""
    import datetime as dt
    if not LOOK.get('painted_only_from') or str(item.get('when') or '').startswith('YYYY'): return False
    if item.get('when') and dt.datetime.fromisoformat(item['when']).date() < dt.date.fromisoformat(LOOK['painted_only_from']): return False
    return not (item.get('art_id') and item.get('ai_generated'))


REF = r'(?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)? \d+:\d+'


def loose_quotes(text, src):
    """Quoted words within a few characters of a Bible reference, in any quotation marks, before or after it, must be exact."""
    out = []
    for m in re.finditer(r"[“\"«]([^“”\"«»]{4,400})[”\"»]|(?<![\w])[‘']([^‘’'\n]{12,400})[’'](?![\w])", text or ''):
        q = m.group(1) or m.group(2); near = text[max(0, m.start() - 24):m.start()] + ' ## ' + text[m.end():m.end() + 24]
        if re.search(REF, near.split(' ## ')[1]) or re.search(REF + r'(?:\s+(?:says|reads|puts it))?[^.?!\w]*$', near.split(' ## ')[0]):
            if norm(q).strip('….,;:—– ') not in src: out.append(f'quoted beside a reference but not exact Scripture: “{q[:60]}”')
    return out


def look_errors(pack):
    """Every post on every channel is one of the painted layouts. There is no emergency exception: when a painting is not
    available the week uses an approved painted backup (tools/coverage.py --plan) or leaves the slot open and flags it."""
    if str(pack.get('pack') or '').startswith('YYYY'): return []
    own = os.path.join(ROOT, 'content', 'schedules', f"{pack.get('pack') or pack.get('month')}.json")
    pulled = {x['id'] for x in json.load(open(own)) if x.get('pulled')} if os.path.exists(own) else set()
    art = {s['id']: s.get('art_id') for s in pack.get('illustrated', [])}
    return [f"{p.get('id', p['media'])}: only approved paintings are published from {LOOK['painted_only_from']} (galaxy and drawn scenes are retired); use an illustrated spec, a painted backup, or leave the slot open and flag it"
            for p in pack['posts'] if p.get('id') not in pulled and retired_look(dict(when=p.get('when'), art_id=art.get(p['media']), ai_generated=True))]


def label_rows(pack, specs):
    """What disclosure.decide needs to know about each painted post."""
    from illustrated.timeline import spec_arts
    return [dict(id=p.get('id') or p['media'], channel=p['channel'], arts=spec_arts(specs[p['media']], PLACE[p['channel']]), track=specs[p['media']].get('track'),
                 pair=p.get('pair') if p.get('experiment') else None) for p in pack['posts'] if p['media'] in specs]


def illustrated_errors(pack, exps_running):
    """Painted posts need content/illustrated.json enabled, WR_ART_STORE pointing at the private store, unaltered files for every
    painting and track used, both approvals, a layout, and spacing. In a running layout experiment the arm IS the layout."""
    specs = pack.get('illustrated')
    if not specs: return []
    from illustrated import store as IS, checks as IC
    errs = []
    if not IS.enabled(): return ['illustrated specs present but ' + ('no art store was given (set WR_ART_STORE), so the painted look is not active' if IS.config().get('enabled') else 'content/illustrated.json has "enabled": false (the redesign is not active)')]
    try: st = IS.open_store()
    except Exception as e: return [f'illustrated store unavailable: {e}']
    from illustrated.timeline import spec_arts
    bad = st.verify(sorted({a for s in specs for pl in ('tt', 'ig', 'pin') if s.get(pl) for a in spec_arts(s, pl)} | {s['track'] for s in specs if s.get('track')}))   # what this pack uses; the planner skips other damage
    if bad: return [f'illustrated store failed its hash check: {", ".join(bad[:5])}']
    if pack.get('template', 1) < 4: errs.append('illustrated specs need a template-4 pack')
    from illustrated import eligibility as IE, timeline as IT, layouts as IL
    for s in specs:
        for pl in ('tt', 'ig', 'pin'):
            if s.get(pl) and s[pl].get('layout') in IL.LAYOUTS[pl]:   # the real composer runs in the check: words that don't fit never ship
                try:
                    for _, _, sp in (IL.scenes_of(st, s, pl) if s[pl]['layout'] == 'story' else [IL.still(st, s, pl)]):
                        if sp['layout'] == 'immersive' and IL.contrast(sp) < 3: errs.append(f"{sp['id']}: words over {sp['art']} are too hard to read (contrast under 3 to 1); change the crop or the painting")
                except (IL.Fit, KeyError) as e: errs.append(f'layout: {e}')
    hist = IC.repo_history(ROOT, exclude=pack.get('pack'))
    by = {s['id']: s for s in specs}
    for s in specs: errs += IC.spec_errors(st, s, history=hist, when=None, draft=False)
    from illustrated.layouts import LAYOUTS
    arms = {n: set(e.get('layout_arms', [])) for n, e in exps_running.items() if e.get('layout_arms')}
    for p in pack['posts']:
        x = p.get('experiment') or {}; tag = p.get('id', p['media'])
        if p['media'] in by:
            s = by[p['media']]; pl = PLACE[p['channel']]
            if not s.get(pl): errs.append(f"{tag}: illustrated spec {s['id']} has no {pl} composition"); continue
            if s[pl].get('layout') not in LAYOUTS[pl]: errs.append(f"{tag}: {s['id']}/{pl} needs a layout ({', '.join(LAYOUTS[pl])})"); continue
            if x.get('name') in arms and s[pl]['layout'] != x.get('arm'): errs.append(f"{tag}: arm {x.get('arm')} of {x['name']} must use the {x.get('arm')} layout, not {s[pl]['layout']}")
            if not s.get('track') and pl != 'pin': errs.append(f'{tag}: a video needs a soundtrack')
            for k in ('caption', 'alt', 'title', 'board'):
                v = s['posts'][pl].get(k)
                if v and p.get(k) != v: errs.append(f"{tag}: post {k} must equal its illustrated spec's checked {k}")
            arts = spec_arts(s, pl)
            for a in arts:
                ok, why = IE.eligible(st, a, p['when'], p['channel'], care_ok=bool(s.get('care_reviewed')), manual=bool(s.get('manual_pick')), beside=arts)
                if not ok: errs.append(f'{tag}: {why}')
            sec = exps_running.get(x.get('name'), {}).get('seconds')
            if sec and s[pl].get('seconds', 13) != sec: errs.append(f"{tag}: every film in {x['name']} runs {sec} s, this one {s[pl].get('seconds', 13)}")
            w = s[pl]; words = ' '.join(str(f.get(k) or '') for f in IC.fields_of(w) for k in ('label', 'hook', 'title', 'body', 'close'))
            words += ' ' + s['posts'][pl].get('caption', '') + ' ' + (s['posts'][pl].get('title') or '')
            errs += [f'{tag}: {e}' for e in IE.copy_date_errors(words, p['when'])]
        elif x.get('name') in arms and x.get('arm') in arms[x['name']]:
            errs.append(f"{tag}: arm {x['arm']} of {x['name']} needs a painted spec")
    import disclosure as DC   # which posts need the AI label is decided by the art store, never written by hand
    need = DC.decide(DC.register(st), label_rows(pack, by))
    for p in pack['posts']:
        if p['media'] in by and p.get('ai_label') is not None and p['ai_label'] is not need[p.get('id') or p['media']]['needs']:
            errs.append(f"{p.get('id', p['media'])}: ai_label is computed ({'; '.join(need[p.get('id') or p['media']]['why']) or 'not needed'}); remove it from the pack")
    import engagement
    care = {s['id'] for s in specs if s.get('care_reviewed')}
    errs += engagement.errors(pack, {s['id']: ' '.join(IC.screen_text(s[pl]) for pl in ('tt', 'ig') if s.get(pl)) for s in specs}, {p.get('id') or p['media'] for p in pack['posts'] if p['media'] in care})
    if not pack.get('reserve'): errs += IT.spacing_errors(pack, st, ROOT)   # backups are spaced when used (tools/coverage.py)
    return errs


def check(pack):
    errs = []
    srcs = {}
    def src(v): return ' '.join(passage(b, c, a, z) for b, c, a, z in v)
    for v in pack['videos']:
        text = ' '.join(c for p in v['pages'] if not p.get('style') for c in p['chunks'])
        s = src(v['verify']); srcs[v['id']] = s
        if norm(text) != norm(s): errs.append(f"{v['id']}: verse text != WEB\n   have: {text}\n   WEB:  {s}")
        if v.get('music') not in ('D', 'F', 'G'): errs.append(f"{v['id']}: music must be D, F or G")
        if pack.get('template', 1) >= 2:
            for k in ('hook', 'kicker', 'go_deeper'):
                if not v.get(k): errs.append(f"{v['id']}: missing {k}")
            if v.get('hook_em') and v['hook_em'] not in v.get('hook', ''): errs.append(f"{v['id']}: hook_em not in hook")
    for i in pack['images']:
        s = src(i['verify']); srcs[i['id']] = s
        if norm(i['quote']) != norm(s): errs.append(f"{i['id']}: quote != WEB\n   have: {i['quote']}\n   WEB:  {s}")
        if pack.get('template', 1) >= 2:
            for k in ('kicker', 'headline', 'go_deeper'):
                if not i.get(k): errs.append(f"{i['id']}: missing {k}")
            if i.get('headline_em') and i['headline_em'] not in i.get('headline', ''): errs.append(f"{i['id']}: headline_em not in headline")
    used_places = {}
    for p in pack['posts']: used_places.setdefault(p['media'], set()).add(p['channel'])
    for v in pack.get('payoff', []):
        s_ = src(v['verify']); srcs[v['id']] = s_
        if norm(v['quote']) != norm(s_): errs.append(f"{v['id']}: quote != WEB\n   have: {v['quote']}\n   WEB:  {s_}")
        if v.get('key') not in v['quote']: errs.append(f"{v['id']}: key must be an exact substring of quote")
        if v.get('music') not in ('D', 'F', 'G'): errs.append(f"{v['id']}: music must be D, F or G")
        if not 6 <= v.get('seconds', 9) <= 15: errs.append(f"{v['id']}: payoff videos run 6-15 s")
        for k in ('kicker', 'head', 'go_deeper', 'ref'):
            if not v.get(k): errs.append(f"{v['id']}: missing {k}")
        for place in ('', 'ig'):
            h, em = ((v.get(place) or {}).get('head'), (v.get(place) or {}).get('head_em')) if place else (v.get('head'), v.get('head_em'))
            if h and em and em not in h: errs.append(f"{v['id']}: {place or 'head'}_em not in head")
        if 'instagram' in used_places.get(v['id'], ()) and 'tiktok' in used_places.get(v['id'], ()):
            ig = v.get('ig') or {}
            if not (ig.get('head') and ig['head'] != v['head']):
                errs.append(f"{v['id']}: used on TikTok and Instagram, so it needs its own Instagram headline (\"ig\": {{\"head\": ...}})")
        if len(v['quote'].split()) > 40: errs.append(f"{v['id']}: quote over 40 words; payoff videos need a short passage")
        blob = ' '.join([v['kicker'], v['head'], v['go_deeper']] + [str((v.get('ig') or {}).get(k, '')) for k in ('kicker', 'head')])
        for rx, why, cs in BANNED:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f"{v['id']}: on-screen text breaks rule: {why}")
    for v in pack.get('lab', []):
        if v.get('family') not in ('cinematic', 'memorize', 'plan'): errs.append(f"{v['id']}: unknown lab family"); continue
        if v.get('music') not in ('D', 'F', 'G'): errs.append(f"{v['id']}: music must be D, F or G")
        if v['family'] in ('cinematic', 'memorize'):
            s_ = src(v['verify']); srcs[v['id']] = s_
            if norm(v['quote']) != norm(s_): errs.append(f"{v['id']}: quote != WEB\n   have: {v['quote']}\n   WEB:  {s_}")
        if v['family'] == 'cinematic' and v.get('key') not in v['quote']: errs.append(f"{v['id']}: key must be a substring of quote")
        if v['family'] == 'plan':
            gt = re.sub(r'\s+', '', guide_text(v.get('link', '')))
            for d, reading in v['days']:
                for part in re.split(r'\s*[·;]\s*', reading):
                    if re.sub(r'\s+', '', part) not in gt: errs.append(f"{v['id']}: day {d} reading '{part}' not in the linked guide")
        if any(p['channel'] == 'pinterest' and p['media'] == v['id'] for p in pack['posts']): errs.append(f"{v['id']}: lab formats are vertical; not for Pinterest")
        blob = ' '.join(str(v.get(k, '')) for k in ('kicker', 'head', 'tip', 'go_deeper'))
        for rx, why, cs in BANNED:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f"{v['id']}: on-screen text breaks rule: {why}")
    for c in pack.get('carousels', []):
        if not 3 <= len(c['slides']) <= 10: errs.append(f"{c['id']}: carousels need 3–10 slides")
        if c['slides'][0]['kind'] != 'cover' or c['slides'][-1]['kind'] != 'end': errs.append(f"{c['id']}: first slide is the cover, last is the end card")
        for k in ('kicker', 'go_deeper', 'link'):
            if not c.get(k): errs.append(f"{c['id']}: missing {k}")
        gt = guide_text(c.get('link', ''))
        if not gt: errs.append(f"{c['id']}: no guide text for {c.get('link')} (content/guides-text/)")
        for n, sl in enumerate(c['slides'], 1):
            if sl['kind'] == 'verse':
                ws = src(sl['verify']); srcs[f"{c['id']}#{n}"] = ws
                if norm(sl['quote']).strip('…. ') not in norm(ws) or len(sl['quote']) < 0.6 * len(ws):
                    errs.append(f"{c['id']} slide {n}: quote != WEB\n   have: {sl['quote']}\n   WEB:  {ws}")
            claim = ' '.join([sl.get('heading', '')] + sl.get('body', []) + [sl.get('note', '')]).strip()
            if claim and sl.get('voice') != 'prayer':
                for b in unsourced(claim, gt): errs.append(f"{c['id']} slide {n}: not in the linked guide (keep context and answers to our own guide text): “{b[:70]}”")
    for v in pack['videos']:
        for p in v['pages']:
            if p.get('style') == 'answer':
                for b in unsourced(' '.join(p['chunks']), guide_text(v.get('link', ''))):
                    errs.append(f"{v['id']}: answer page not in the linked guide: “{b[:70]}”")
    for s_ in pack.get('lamplight', []):
        if s_.get('verify'): srcs[s_['id']] = passage(*s_['verify'])
    if pack.get('illustrated'):  # their on-screen and caption verses are WEB sources for the caption quote check
        from illustrated.checks import spec_verses as _sv
        for s_ in pack['illustrated']:
            vs = _sv(s_)
            if vs: srcs[s_['id']] = ' '.join(passage(*v) for v in vs)
    allsrc = ' '.join(srcs.values())
    files = {v['id'] for v in pack['videos']} | {i['id'] for i in pack['images']} | {c['id'] for c in pack.get('carousels', [])} | {v['id'] for v in pack.get('payoff', []) + pack.get('lab', [])}
    files |= {s_['id'] for s_ in pack.get('lamplight', [])} | {s_['id'] for s_ in pack.get('illustrated', [])}
    payoff_ids = {v['id'] for v in pack.get('payoff', []) + pack.get('lab', [])} | {s_['id'] for s_ in pack.get('lamplight', []) if s_.get('place') in ('tt', 'ig')}
    payoff_ids |= {s_['id'] for s_ in pack.get('illustrated', [])}   # illustrated tt/ig placements are 13 s Reels
    car_ids = {c['id'] for c in pack.get('carousels', [])}
    if pack.get('template', 1) >= 4:
        exps = {e['name']: e for e in REGISTRY['experiments'] if e['status'] == 'running'}
        running = [e['channel'] for e in exps.values()]
        if len(running) != len(set(running)): errs.append('content/experiments.json: more than one running experiment on a channel')
    else:
        exps = {e['name']: e for e in pack.get('experiments', [])}
    for e in exps.values():
        for k in (('hypothesis', 'metrics', 'arms', 'decision') if pack.get('template', 1) >= 4 else ('hypothesis', 'metric', 'arms', 'min_per_arm')):
            if not e.get(k): errs.append(f"experiment {e['name']}: missing {k}")
    ids = [p.get('id') for p in pack['posts']]
    if pack.get('template', 1) >= 3 and len(set(ids)) != len(ids): errs.append('post ids must be unique')
    for n, p in enumerate(pack['posts']):
        tag = f"post {n + 1} ({p['channel']} {p['when']})"
        if p['media'] not in files: errs.append(f'{tag}: unknown media {p["media"]}')
        if pack.get('template', 1) >= 3:
            if not p.get('id'): errs.append(f'{tag}: missing id')
            if p.get('purpose') not in PURPOSES: errs.append(f'{tag}: purpose must be one of {PURPOSES}')
            if p.get('desired_response') is not None and p['desired_response'] not in DESIRED: errs.append(f'{tag}: desired_response must be one of {DESIRED}')
            if p.get('series') is not None and (not isinstance(p['series'], str) or not p['series'].strip()): errs.append(f'{tag}: series must be a non-empty name')
            x = p.get('experiment')
            if x and (x.get('name') not in exps or x.get('arm') not in exps[x['name']]['arms']): errs.append(f'{tag}: unknown or not-running experiment/arm {x}')
            if x and pack.get('template', 1) >= 4 and exps.get(x.get('name'), {}).get('channel') != p['channel']:
                errs.append(f'{tag}: experiment {x.get("name")} runs on {exps.get(x.get("name"), {}).get("channel")}, not {p["channel"]}')
        if pack.get('template', 1) >= 4 and p['channel'] == 'instagram' and CADENCE['instagram_feed']['status'] == 'paused':
            if p['media'] not in payoff_ids and p['media'] not in {v['id'] for v in pack['videos']}:
                errs.append(f'{tag}: Instagram feed posts (images, carousels) are paused (content/cadence.json); use a Reel')
            if p['media'] in car_ids and p['channel'] == 'pinterest': errs.append(f'{tag}: Pinterest takes one image, not a carousel')
        if str(pack.get('pack') or '') >= '2027-W01' and not pack.get('reserve') and str(p['when'])[:4] != 'YYYY':
            import datetime as _d; from zoneinfo import ZoneInfo as _Z
            w_ = _d.datetime.fromisoformat(p['when']).astimezone(_Z('America/Chicago')); usual = {CADENCE['channels'][p['channel']]['time']} | ({'21:00'} if p['channel'] == 'tiktok' else set())
            if w_.strftime('%H:%M') not in usual: errs.append(f"{tag}: {w_:%-I:%M %p} Central is not this channel's time ({', '.join(sorted(usual))})")
            lab = p.get('when_label') or ''
            if lab and not (w_.strftime('%a %b %-d') in lab and w_.strftime('%-I:%M %p') in lab): errs.append(f'{tag}: when_label "{lab}" does not say {w_:%a %b %-d, %-I:%M %p}')
        if p['link'] not in GUIDE_URLS: errs.append(f'{tag}: link not a known guide: {p["link"]}')
        if 'Worship Room' not in p['caption']: errs.append(f'{tag}: caption must name "Worship Room"')
        if p['channel'] == 'pinterest' and not (p.get('title') and p.get('board') and p.get('alt')):
            errs.append(f'{tag}: pinterest needs title, board, alt')
        if p['channel'] == 'instagram' and p['media'] not in car_ids and p['media'] not in payoff_ids and p['media'].startswith('i') and not p.get('alt'):
            errs.append(f'{tag}: instagram image needs alt')
        if p['channel'] == 'pinterest' and len(p['caption']) > 500: errs.append(f'{tag}: Pinterest descriptions max 500 characters (has {len(p["caption"])})')
        if p['caption'].count('!') > 1: errs.append(f'{tag}: too many exclamation points')
        if len(re.findall(r'#\w+', p['caption'])) > 5: errs.append(f'{tag}: more than 5 hashtags')
        for field in ('caption', 'alt', 'title'):
            t = p.get(field, '')
            for q, after in re.findall(r'[“"]([^“”"]+)[”"](.{0,40})', t, re.S):
                if (len(q.split()) >= 6 or re.match(r'[\s(,.]*(?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)? \d+:\d+', after)) and norm(q).rstrip('….,;: ') not in norm(allsrc):   # a partial quotation may close with its own punctuation
                    errs.append(f'{tag}: quoted text in {field} not found in this pack\'s WEB passages: “{q[:60]}…”')
            for rx, why, cs in BANNED:
                if re.search(rx, t, 0 if cs else re.I): errs.append(f'{tag}: {field} breaks rule: {why}')
            errs += [f'{tag}: {field}: {e}' for e in loose_quotes(t, norm(allsrc))]
    for s_ in pack.get('illustrated', []):   # the same rule for the words on screen; a reference anywhere on that screen counts
        def strings(o):
            if isinstance(o, str): return [o]
            if isinstance(o, dict): return [x for k, v in o.items() if k not in ('verify', 'art_id', 'layout', 'body_kind', 'hook_em', 'title_em') for x in strings(v)]
            return [x for v in o for x in strings(v)] if isinstance(o, list) else []
        for pl in ('tt', 'ig', 'pin'):
            if not s_.get(pl): continue
            ws = [w.replace('|', ' ') for w in strings(s_[pl])]; has_ref = any(re.search(REF, w) for w in ws)
            for w in ws:
                bad = loose_quotes(w, norm(allsrc)) or (loose_quotes(w + ' Psalm 1:1', norm(allsrc)) if has_ref else []) or [f'quoted words not in this pack\'s Scripture: “{q[:60]}”' for q in re.findall(r'[“"]([^“”"]+)[”"]', w) if len(q.split()) >= 6 and norm(q).strip('….,;: ') not in norm(allsrc)]
                errs += [f"{s_['id']} {pl}, on screen: {b}" for b in bad]
    for v in pack['videos']:
        blob = ' '.join([v.get('hook', ''), v['kicker'], v.get('end_line', ''), v.get('go_deeper', ''), v.get('leadin', '')] + [c for p in v['pages'] for c in p['chunks']])
        for rx, why, cs in BANNED:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f"{v['id']}: on-screen text breaks rule: {why}")
    for c in pack.get('carousels', []):
        blob = ' '.join([c.get('kicker', ''), c.get('go_deeper', '')] + [' '.join([sl.get(k, '') if isinstance(sl.get(k), str) else ' '.join(sl.get(k, [])) for k in ('headline', 'sub', 'heading', 'body', 'note', 'close', 'label')]) for sl in c['slides']])
        if blob.count('!') > 1: errs.append(f"{c['id']}: more than one exclamation point")
        for rx, why, cs in BANNED:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f"{c['id']}: on-screen text breaks rule: {why}")
    for i in pack['images']:
        blob = ' '.join([i.get('kicker', ''), i.get('headline', ''), i.get('leadin', ''), i.get('go_deeper', ''), i.get('footer', '')])
        for rx, why, cs in BANNED:
            if re.search(rx, blob, 0 if cs else re.I): errs.append(f"{i['id']}: on-screen text breaks rule: {why}")
    errs += cadence_errors(pack)
    errs += review_window_errors(pack)
    running_now = {e['name']: e for e in REGISTRY['experiments'] if e['status'] == 'running'}
    errs += lamplight_errors(pack, running_now)
    if pack.get('lamplight') and pack.get('template', 1) < 4: errs.append('lamplight specs need a template-4 pack')
    errs += illustrated_errors(pack, running_now)
    errs += weekday_plan_errors(pack, running_now)
    if pack.get('template', 1) >= 4: errs += pairing_errors(pack, running_now) + hold_errors(pack) + look_errors(pack)
    return errs


def build(pack, month):
    import render, music
    from playwright.sync_api import sync_playwright
    out = os.path.join(ROOT, 'media', month); os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b = render.launch(p); page = b.new_page()
        render.render_images(page, pack['images'], out)
        render.render_videos(page, pack['videos'], out)
        render.render_carousels(page, pack.get('carousels', []), out)
        import formats
        places = {}
        for p in pack['posts']: places.setdefault(p['media'], set()).add(PLACE[p['channel']])
        for v in pack.get('payoff', []):
            v['_renders'] = {pl: formats.render(page, v, pl, out, music) for pl in sorted(places.get(v['id'], ()))}
        import lab
        for v in pack.get('lab', []):  # new-format trials (tools/lab.py families); vertical 1080x1920 only
            v['_renders'] = {pl: formats.render(page, v, pl, out, music, html_fn=lambda spec, place: lab.FAMILIES[spec['family']](spec))
                             for pl in sorted(places.get(v['id'], ()))}
        if pack.get('lamplight'):
            from lamplight.render import render_post
            for s_ in pack['lamplight']:
                pl = s_['place']
                if pl in places.get(s_['id'], ()):
                    r = render_post(s_, pl, out, page); s_['_render'] = r
                    if r['errors']: raise SystemExit(f"lamplight render failed for {s_['id']}: {r['errors']}")
        b.close()
    if pack.get('illustrated'):  # gated by illustrated_errors in check(): enabled, verified store, approved paintings
        from illustrated import store as IS, layouts as IC
        st = IS.open_store()
        for s_ in pack['illustrated']:
            s_['_renders'] = {}
            for pl in sorted(places.get(s_['id'], ())):
                path = os.path.join(out, f"{s_['id']}-{pl}." + ('png' if pl == 'pin' else 'mp4'))
                s_['_renders'][pl] = IC.pin(st, s_, path) if pl == 'pin' else IC.film(st, s_, pl, path)
                if pl != 'pin':   # the finished film is measured before anything is published
                    from illustrated.audio_qa import measure
                    q = measure(path, film=True); s_['_renders'][pl]['audio'] = {k: q[k] for k in ('lufs', 'peak', 'phone', 'mono_loss', 'tail_down', 'seam')}
                    if q['errors']: raise SystemExit(f"sound check failed for {s_['id']}-{pl}: {'; '.join(q['errors'])}")
                    print(f"sound {s_['id']}-{pl}: {q['lufs']} LUFS, peak {q['peak']}, phone {q['phone']}, tail {q['tail_down']} dB down, seam {q['seam']}" + (f" (note: {'; '.join(q['warnings'])})" if q['warnings'] else ''))
    sil = os.path.join(out, '_silent')
    for v in pack['videos']:
        tl = json.load(open(os.path.join(sil, v['id'] + '.timeline.json')))
        wav = os.path.join(sil, v['id'] + '.wav')
        music.make(v['music'], tl['total'], wav, v['id'])
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(sil, v['id'] + '.mp4'), '-i', wav,
                        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest',
                        '-movflags', '+faststart', os.path.join(out, v['id'] + '.mp4')], check=True)
        p0 = [e for e in tl['events'] if e[0].startswith('p0')][0][2]
        v['thumbnail_ms'] = int((p0 - 0.5) * 1000)
        v['seconds'] = tl['total']
    shutil.rmtree(sil)


def carousel_alt(c, sl, n):
    bg = 'Parchment card on a purple galaxy background' if sl['kind'] in ('verse', 'text') else 'Purple galaxy background'
    parts = {'cover': lambda: f"{c['kicker']}: {sl['headline']} {sl.get('sub', '')} Swipe.",
             'verse': lambda: f"“{sl['quote']}” {sl['ref']}. {sl.get('note', '')}",
             'text': lambda: f"{sl['heading']}{'' if sl['heading'].rstrip()[-1:] in '.?!:' else '.'} {' '.join(sl['body'])}",
             'end': lambda: f"Worship Room. {sl.get('close', '')} Go deeper: {c['go_deeper']}. worshiproom.com."}
    return re.sub(r'\s+', ' ', f"Slide {n} of {len(c['slides'])}. {bg}. {parts[sl['kind']]()}").strip()


def schedule_and_preview(pack, month):
    bdir = os.path.join(ROOT, 'build', month); os.makedirs(bdir, exist_ok=True)
    pdir = os.path.join(ROOT, 'previews', month); os.makedirs(pdir, exist_ok=True)
    vids = {v['id']: v for v in pack['videos']}
    cars = {c['id']: c for c in pack.get('carousels', [])}
    pays = {v['id']: v for v in pack.get('payoff', []) + pack.get('lab', [])}
    sched = []
    label = {}
    if pack.get('illustrated'):
        import disclosure as DC
        from illustrated import store as _IS
        label = DC.decide(DC.register(_IS.open_store()), label_rows(pack, {x['id']: x for x in pack['illustrated']}))
    for p in sorted(pack['posts'], key=lambda p: p['when']):
        base = MEDIA_BASE + month + '/'
        item = dict(p, guide=guide_slug(p['link']))
        pid = p.get('id') or f"{month}-{CH[p['channel']]}-{p['when'][5:10]}"
        item['id'] = pid
        item['tracked_link'] = utm(p['link'], p['channel'], month, pid, item['guide'])
        lls = {x['id']: x for x in pack.get('lamplight', [])}
        ills = {x['id']: x for x in pack.get('illustrated', [])}
        if p['media'] in ills:
            sp = ills[p['media']]; pl = PLACE[p['channel']]; r = (sp.get('_renders') or {}).get(pl, {})
            if pl == 'pin': item.update(kind='image', format='illustrated', placement=pl, url=f"{base}{p['media']}-pin.png")
            else: item.update(kind='video', format='illustrated', placement=pl, url=f"{base}{p['media']}-{pl}.mp4",
                              thumbnail_ms=r.get('thumbnail_ms', 0), seconds=r.get('seconds', 13), track=sp['track'])
            from illustrated.checks import spec_verses
            from illustrated import store as IS, layouts as IL
            from illustrated.checks import fields_of
            from illustrated.timeline import spec_arts
            st = IS.open_store(); arts = spec_arts(sp, pl); lk = [(st.comps.get(a) or {}) for a in arts]
            _rot = [(IS.open_store().register.get(a_) or {}).get('rotation') or {} for a_ in arts]
            if any(r_.get('weekdays') or r_.get('season') or r_.get('season_by_channel') for r_ in _rot): item['days_ruled'] = True   # never moved to another day without the store
            item.update(creative_version=IL.VERSION, ai_generated=True, art_id=arts[0], layout=sp[pl]['layout'], hook=fields_of(sp[pl])[0].get('hook') or sp[pl].get('title'), verses=spec_verses(sp, pl))
            if len(arts) > 1: item['arts'] = arts
            item.update(ai_label=label[p.get('id') or p['media']]['needs'], ai_label_why=label[p.get('id') or p['media']]['why'])   # Pinterest: whether the description needs the line
            # what the viewer saw, in plain words, so results can be read by it later (tools/ledger.py)
            item.update(setting='/'.join(dict.fromkeys(c.get('place') or '?' for c in lk)), tone='/'.join(dict.fromkeys((c.get('look') or {}).get('tone') or '?' for c in lk)), color='/'.join(dict.fromkeys((c.get('look') or {}).get('hue') or '?' for c in lk)))
            if pl != 'pin': item.update(family=st.family(sp['track']), music=(st.tracks.get(sp['track']) or {}).get('music'))
        elif p['media'] in lls:
            sp = lls[p['media']]; pl = sp['place']
            if pl == 'pin': item.update(kind='image', format='lamplight', placement=pl, url=f"{base}{p['media']}-pin.png")
            else: item.update(kind='video', format='lamplight', placement=pl, url=f"{base}{p['media']}-{pl}.mp4", thumbnail_ms=0, seconds=sp.get('seconds'))
            item['creative_version'] = 'lamplight-2'
        elif p['media'] in pays:
            pl = PLACE[p['channel']]; r = (pays[p['media']].get('_renders') or {}).get(pl, {})
            item.update(kind='video', format='payoff', placement=pl, url=f"{base}{p['media']}-{pl}.mp4",
                        thumbnail_ms=r.get('thumbnail_ms', 2200), seconds=r.get('seconds', pays[p['media']].get('seconds', 9)))
        elif p['media'] in vids:
            item.update(kind='video', url=base + p['media'] + '.mp4', thumbnail_ms=vids[p['media']].get('thumbnail_ms', 2000), seconds=vids[p['media']].get('seconds'))
        elif p['media'] in cars:
            c = cars[p['media']]; size = 'tt' if p['channel'] == 'tiktok' else 'ig'
            item.update(kind='carousel', images=[{'url': f"{base}{c['id']}-{size}-{n:02d}.png", 'alt': carousel_alt(c, sl, n)}
                                                 for n, sl in enumerate(c['slides'], 1)])
        else:
            item.update(kind='image', url=base + p['media'] + '.png')
        # what exactly the viewer saw: a creative-system version stamp (recoverable later even if the renderer changes)
        if not item.get('creative_version'):
            lab = next((x for x in pack.get('lab', []) if x['id'] == p['media']), None)
            item['creative_version'] = (f"lab-{lab['family']}-1" if lab else
                                        {'payoff': 'payoff-1'}.get(item.get('format'), {'video': 'current-1', 'carousel': 'carousel-1', 'image': 'image-1'}[item['kind']]))
        sched.append(item)
    json.dump(sched, open(os.path.join(bdir, 'schedule.json'), 'w'), indent=1, ensure_ascii=False)
    os.makedirs(os.path.join(ROOT, 'content', 'schedules'), exist_ok=True)  # committed: analyze.py joins metrics to it
    prev = os.path.join(ROOT, 'content', 'schedules', month + '.json')
    if os.path.exists(prev):  # a rebuild never forgets which posts already exist in Buffer (or were pulled)
        old = {x['id']: x for x in json.load(open(prev))}
        for it in sched:
            for k in ('buffer_id', 'pulled', 'pulled_at'):
                if old.get(it['id'], {}).get(k): it[k] = old[it['id']][k]
    json.dump(sched, open(os.path.join(ROOT, 'content', 'schedules', month + '.json'), 'w'), indent=1, ensure_ascii=False)
    e = lambda s: html.escape(s or '', quote=True)
    rel = '../../media/' + month + '/'
    cards = []
    for n, p in enumerate(sched, 1):
        if p['kind'] == 'video':
            media = f'<video controls playsinline preload=metadata src="{rel}{os.path.basename(p["url"])}#t=0.1"></video>'
        elif p['kind'] == 'carousel':
            media = '<div class=strip>' + ''.join(f'<img loading=lazy src="{rel}{os.path.basename(i["url"])}" alt="{e(i["alt"])}">' for i in p['images']) + '</div>'
        else:
            media = f'<img src="{rel}{os.path.basename(p["url"])}" alt="{e(p.get("alt"))}">'
        x = p.get('experiment')
        rows = ''.join(f'<div class=f><b>{k}</b><div>{e(v).replace(chr(10), "<br>")}</div></div>' for k, v in
                       [('purpose', p.get('purpose')), ('experiment', x and f"{x['name']} · arm {x['arm']}"), ('title', p.get('title')),
                        ('caption', p.get('caption')), ('alt', p.get('alt')), ('board', p.get('board')),
                        ('AI disclosure', None if p.get('ai_label') is None else ('yes: ' + '; '.join(p['ai_label_why'])) if p['ai_label'] else 'not needed: reads as a painting' + ('' if p['channel'] == 'pinterest' else ', recorded instruments')),
                        ('tracked link' if p['channel'] == 'pinterest' else 'guide', p['tracked_link'] if p['channel'] == 'pinterest' else p['link'])] if v)
        cards.append(f'<article class=card><div class=m>{media}</div><div><div class=meta><span class=ch>{p["channel"]}</span>'
                     f'<span>#{n} · {e(p["id"])}</span><span class=when>{e(p["when_label"])}</span></div>{rows}</div></article>')
    exp = ''.join(f'<li><b>{e(x["name"])}</b>: {e(x["hypothesis"])} Metric: {e(x["metric"])}; arms {e(" vs ".join(x["arms"]))}; '
                  f'judged at {x["min_per_arm"]}+ posts per arm.</li>' for x in pack.get('experiments', []))
    page = f'''<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content="noindex,nofollow"><title>Worship Room social: {month} pack</title>
<style>body{{margin:0;background:#0D0620;color:#ece8f7;font:15px/1.55 system-ui,sans-serif}}.w{{max-width:1080px;margin:0 auto;padding:32px 20px 80px}}
h1{{font:500 28px Georgia,serif;margin:0 0 6px}}.lede{{color:#a59dbf;margin:0 0 24px}}ul{{color:#cfc7e6}}
.card{{display:grid;grid-template-columns:260px 1fr;gap:20px;background:#160d2e;border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:16px;margin-bottom:14px}}
.m video,.m>img{{width:100%;border-radius:10px;background:#000}}.strip{{display:flex;gap:6px;overflow-x:auto}}.strip img{{width:200px;border-radius:8px}}
.meta{{display:flex;gap:12px;margin-bottom:8px;color:#a59dbf}}
.ch{{color:#c4b5fd;font-weight:600;text-transform:capitalize}}.when{{margin-left:auto;color:#fff}}
.f{{border-top:1px solid rgba(255,255,255,.08);padding:8px 0;word-break:break-word}}.f b{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#a78bfa}}
@media(max-width:700px){{.card{{grid-template-columns:1fr}}}}</style></head><body><div class=w>
<h1>{month}: {len(sched)} posts</h1><p class=lede>{e(pack.get('note', ''))}</p>{f"<h2>Experiments</h2><ul>{exp}</ul>" if exp else ""}{''.join(cards)}</div></body></html>'''
    open(os.path.join(pdir, 'index.html'), 'w').write(page)
    print('preview', PREVIEW_BASE + month + '/')


if __name__ == '__main__':
    path = sys.argv[1]
    pack = json.load(open(path))
    month = pack.get('pack') or pack['month']
    errs = check(pack)
    if errs:
        print('CHECK FAILED:'); [print(' -', x) for x in errs]; sys.exit(1)
    print('checks passed:', len(pack.get('illustrated', [])), 'painted specs,', len(pack.get('payoff', [])), 'payoff videos,', len(pack['videos']), 'videos,', len(pack['images']), 'images,', len(pack.get('carousels', [])), 'carousels,', len(pack['posts']), 'posts')
    if '--check' in sys.argv: sys.exit(0)
    build(pack, month)
    schedule_and_preview(pack, month)
