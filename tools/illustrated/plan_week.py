"""Plan a week of painted posts without anyone choosing by hand.

    python3 tools/illustrated/plan_week.py 2027-W02 [--fail Art1,Art2] [--no-store] [--json out.json]
    python3 tools/illustrated/plan_week.py --outlook 2027-W01 12        # how long the approved paintings last at this pace

For every open slot (content/cadence.json days, minus posts already scheduled or reserved in content/schedules/) it gives:
layout (on Instagram the running layout test decides), painting, soundtrack, and the guides free to link. Rules: one shared
eligibility rule (both approvals, season, weekday, never care or manual paintings), 35 days per painting and channel, 5 days
across channels (stories count every painting, companions rest together), 10 days per melody family and channel, 14 days per guide and
channel, the holds, and variety: not the same kind of place, color, brightness, room or lead instrument twice running. Backup paintings are kept out of ordinary weeks.

If a painting is damaged, unapproved, or none is free, the slot falls to an approved painted backup (`source: backup`), and if
none fits it is a `shortage`: open, flagged, never filled with an older look. Exit 0 = every slot filled, 5 = a shortage.
"""
import datetime as dt, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from zoneinfo import ZoneInfo
from illustrated import timeline as T
from illustrated.eligibility import eligible

ROOT = T.os.path.dirname(T.os.path.dirname(HERE)); TZ = ZoneInfo('America/Chicago')
NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))


# pages about the app, and topics that need a deliberate care review: never suggested automatically
WRITTEN = ('ig-layout.json', 'tt-story.json', 'written.json')   # written.json: single weeks finished ahead
NOT_PLANNED = {'best-prayer-apps', 'is-worship-room-right-for-you', 'worship-room-vs-hallow', 'bible-verses-about-grief', 'prayer-for-grief', 'bible-verses-about-healing', 'prayer-for-healing'}


def written(st):
    """Posts already written in the private store for coming packs: their slots, paintings, music and guides are taken."""
    out = []
    for name in WRITTEN:
      f = st and st.file('specs', name)
      if not f or not os.path.exists(f): continue
      d = json.load(open(f)); packs = {p['id'][:8] for p in d['posts']}
      for k in sorted(packs):
          if os.path.exists(os.path.join(ROOT, 'content', 'schedules', k + '.json')): continue   # built: its own records count from here
          out += T.rows_for(dict(pack=k, illustrated=d['illustrated'], posts=[p for p in d['posts'] if p['id'].startswith(k)]), st, source='written')
    return out


def unusable(st, week, bad=()):
    """Written posts of this week that cannot run as written: {post id: why}. Their slots are planned again."""
    from illustrated.checks import spec_errors
    out = {}
    if not st: return out
    for name in WRITTEN:
        f = st.file('specs', name)
        if not os.path.exists(f): continue
        with open(f) as h: d = json.load(h)
        specs = {s['id']: s for s in d['illustrated']}
        for p in d['posts']:
            if not p['id'].startswith(week): continue
            s = specs[p['media']]; pl = T.PLACE[p['channel']]; hurt = [a for a in T.spec_arts(s, pl) if a in bad] + ([s['track']] if s.get('track') in bad else [])
            why = f"file missing or altered: {', '.join(hurt)}" if hurt else s.get('track') and st.track_blocked(s['track'], s[pl].get('seconds', 13)) and f"soundtrack {s['track']}: {st.track_blocked(s['track'], s[pl].get('seconds', 13))}"
            for a in T.spec_arts(s, pl):
                ok, r = eligible(st, a, p['when'], p['channel'], care_ok=bool(s.get('care_reviewed')), manual=bool(s.get('manual_pick')), beside=T.spec_arts(s, pl)); why = why or (None if ok else r)
            if why: out[p['id']] = why
    return out


def monday(week):
    y, w = week.split('-W'); return dt.date.fromisocalendar(int(y), int(w), 1)


def slots(week, cad, exps, rows):
    """Open slots as (channel, when, arm or None), after everything already committed that week."""
    mon, out = monday(week), []
    for ch, c in cad['channels'].items():
        arms = {}
        for e in exps:
            if e['channel'] != ch or e['status'] != 'running' or not e.get('layout_arms') or not e.get('start_week'): continue
            wp, i = e['weekday_plan'], (mon - monday(e['start_week'])).days // 7
            if i < 0 or (i >= len(wp['order']) and not wp.get('repeat')): continue
            for arm, days in wp[wp['order'][i % len(wp['order'])]].items():
                for d in days: arms[d] = (e['name'], arm)
        mine = [r for r in rows if r['channel'] == ch and mon <= r['when'].astimezone(TZ).date() < mon + dt.timedelta(days=7)]
        taken = {r['when'].astimezone(TZ).date() for r in mine}; left = c['per_week'] - len(mine); h, m = map(int, c['time'].split(':'))
        for d in sorted(set(arms) | (set(c['days']) if len(arms) < c['per_week'] else set()), key=NAMES.index):   # an experiment smaller than the week leaves regular days
            day = mon + dt.timedelta(days=NAMES.index(d))
            if day in taken or left <= 0: continue
            out.append(dict(channel=ch, when=dt.datetime(day.year, day.month, day.day, h, m, tzinfo=TZ).isoformat(), experiment=arms.get(d))); left -= 1
    return sorted(out, key=lambda s: s['when'])


def guides_free(ch, when, rows, holds, me):
    d = dt.datetime.fromisoformat(when); all_ = [g['url'].rstrip('/').split('/')[-1] for g in J('content', 'guides.json')]
    all_ = [g for g in all_ if g not in NOT_PLANNED and os.path.exists(os.path.join(ROOT, 'content', 'guides-text', g + '.txt'))]
    used = {r['guide'] for r in rows if r['channel'] == ch and abs((r['when'] - d).total_seconds()) < T.GUIDE * 86400}
    used |= {h['guide'] for h in holds if h['pack'] != me and h['channel'] == ch and abs((dt.date.fromisoformat(h['date']) - d.date()).days) < T.GUIDE}
    return [g for g in all_ if g not in used]


def choose(st, s, layout, rows, keep, bad, holds, me):
    """Best free painting + soundtrack for a slot, or (None, reason)."""
    ch, when = s['channel'], s['when']; d = dt.datetime.fromisoformat(when); gap = lambda r: abs((r['when'] - d).total_seconds()) / 86400
    free = guides_free(ch, when, rows, holds, me); why = {}
    if not free: return None, 'no guide is free on this channel'
    near = sorted([r for r in rows if r['channel'] == ch and r.get('art_id') and gap(r) < 8], key=gap)[:2]
    C = lambda a: st.comps.get(a) or {}; T_ = st.tracks; lead = lambda t: (T_.get(t) or {}).get('lead') or ((T_.get(t) or {}).get('music') or '').split(' ')[0]
    places = {C(r['art_id']).get('place') for r in near}; sets = {C(a).get('set') for r in near for a in T.arts_of(r)} - {None}; first = near[0]['art_id'] if near else None
    looks = [C(r['art_id']).get('look') or {} for r in near]; kinds = {(T_.get(r.get('track') or r['art_id']) or {}).get('music') for r in near[:1]}; leads = [lead(r['track']) for r in near if r.get('track')]
    recent = {}   # how often each lead instrument was heard on this channel in the last two weeks
    for r in rows:
        if r['channel'] == ch and r.get('track') and gap(r) < 14: recent[lead(r['track'])] = recent.get(lead(r['track']), 0) + 1
    fams = {r['family'] for r in rows if r['channel'] == ch and r.get('family') and gap(r) < T.FAMILY}; best = None
    for a, sc in st.scenes.items():
        comp = st.comps.get(a) or {}
        ok, reason = eligible(st, a, when, ch)
        if a in bad: ok, reason = False, 'file missing or altered'
        elif a in keep: ok, reason = False, 'kept for the backup set'
        elif ok and layout in comp.get('avoid', []): ok, reason = False, f'not composed for {layout}'
        elif ok and any(st.companions(a) & T.arts_of(r) and gap(r) < (T.PAINT_SAME if r['channel'] == ch else T.PAINT_CROSS) for r in rows): ok, reason = False, 'resting'
        if not ok: why[reason] = why.get(reason, 0) + 1; continue
        track = None
        if ch != 'pinterest':
            pool = [a] * (a in T_) + sorted(t for t, x in T_.items() if t != a and x.get('light') in (sc.get('light'), 'any') and not x.get('credit') and not x.get('care') and not x.get('occasion') and not x.get('selective'))
            pool = [t for t in pool if t not in bad and T_[t]['family'] not in fams and not st.track_blocked(t)]
            if not pool: why['no soundtrack free'] = why.get('no soundtrack free', 0) + 1; continue
            use = lambda t: sum(r.get('track') == t for r in rows)
            track = min(pool, key=lambda t: ((lead(t) in leads[:1]) * 3 + (lead(t) in leads[1:]) + (T_[t].get('music') in kinds) + recent.get(lead(t), 0) * .5 - (t == a) * .9 + use(t) * .4, t))
        ago = min([gap(r) for r in rows if a in T.arts_of(r)] or [999]); used = sum(a in T.arts_of(r) for r in rows); lk = comp.get('look') or {}
        same = 2 * (comp.get('place') in places) + 2 * (comp.get('set') in sets) + sum(w * (lk.get('hue') == l.get('hue')) + v * (lk.get('tone') == l.get('tone') == 'dark') for l, w, v in zip(looks, (1, .5), (2, 1)))
        score = (round(same + used * .8, 1), used, sc['guide'] not in free, -min(ago, 400), hashlib.sha256((ch + when + a).encode()).hexdigest())
        if best is None or score < best[0]: best = (score, a, track)
    if not best: return None, '; '.join(f'{n} {k}' for k, n in sorted(why.items(), key=lambda x: -x[1]))
    a, sc = best[1], st.scenes[best[1]]   # the painting's own guide first, then the guides rested longest on this channel
    taken = {r['guide'] for r in rows if r['channel'] == ch and r.get('source') == 'plan' and gap(r) < T.GUIDE}; free = [g for g in free if g not in taken] or free
    rest = lambda g: min([gap(r) for r in rows if r['channel'] == ch and r['guide'] == g] or [999]); free.sort(key=lambda g: (g != sc['guide'], -rest(g), g))
    return dict(art_id=a, track=best[2], guides=free[:8]), None


def plan(week, st, rows=None, fail=(), cad=None, exps=None, backups=None):
    from coverage import blocked
    cad = cad or J('content', 'cadence.json'); exps = exps if exps is not None else J('content', 'experiments.json')['experiments']; holds = J('content', 'holds.json')['holds']
    rows = list(T.history(ROOT, st, exclude=week) if rows is None else rows)
    bad = set(fail) | (st.damaged() if st else set()); broken = unusable(st, week, bad)
    rows += [w for w in written(st) if w['id'] not in {r['id'] for r in rows} and w['id'] not in broken]
    backups = J('content', 'schedules', 'reserve.json') if backups is None else backups; keep = {b.get('art_id') for b in backups}
    out, last = [], {}
    for s in slots(week, cad, exps, rows):
        ch, when = s['channel'], s['when']; d = dt.datetime.fromisoformat(when)
        note = None
        if s['experiment'] and s['experiment'][1] == 'story':   # a story is written ahead; without one the slot is a regular post, outside the test
            s = dict(s, experiment=None); note = 'no story is written for this slot; plan it as a regular post and leave its pair out of the test'
        if s['experiment']: layout = s['experiment'][1]
        elif ch == 'pinterest': layout = 'pin'
        else:
            n = lambda L: sum(r['channel'] == ch and r.get('layout') == L and abs((r['when'] - d).days) < 15 for r in rows); prev = max([r for r in rows if r['channel'] == ch and r['when'] < d and r.get('layout')], key=lambda r: r['when'], default={}).get('layout')
            layout = min([L for L in cad['look']['layouts'][ch] if L != prev and L != 'story'], key=n)
        got, why = choose(st, s, layout, rows, keep, bad, holds, week) if st else (None, 'the private art store is unavailable')
        item = dict(channel=ch, when=when, layout=layout, experiment=dict(name=s['experiment'][0], arm=s['experiment'][1]) if s['experiment'] else None)
        if note: item['note'] = note
        if got: item.update(source='painting', **got); art, tr, fam, guide = got['art_id'], got['track'], st.family(got['track']) if got['track'] else None, got['guides'][0]
        else:
            uses = [(r['channel'], sorted(T.arts_of(r)), r['family'], r['when'], r['verses']) for r in rows if r.get('art_id') or r['verses']]
            gd = guides_free(ch, when, rows, holds, week)
            b = next((b for b in backups if b['channel'] == ch and b['guide'] in gd and not blocked(b, ch, d, uses)), None)
            if b: item.update(source='backup', backup=b['id'], art_id=b['art_id'], layout=b['layout'], experiment=None, why=why); art, tr, fam, guide = b['art_id'], b.get('track'), b.get('family'), b['guide']
            else: item.update(source='shortage', why=why, status='open for review; never filled with an older look'); out.append(item); continue
        rows.append(dict(id=f'plan-{ch}-{when}', channel=ch, when=d, guide=guide, art_id=art, family=None if ch == 'pinterest' else fam, track=tr, layout=item['layout'], illustrated=True, source='plan', verses=frozenset())); out.append(item)
    return out, rows


if __name__ == '__main__':
    from illustrated.store import open_store
    arg = lambda n, x=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else x
    st = None if '--no-store' in sys.argv else open_store()
    if '--outlook' in sys.argv:
        k = sys.argv.index('--outlook'); mon, n = monday(sys.argv[k + 1]), int(sys.argv[k + 2]); rows = None
        for i in range(n):
            y, w, _ = (mon + dt.timedelta(weeks=i)).isocalendar(); o, rows = plan(f'{y}-W{w:02d}', st, rows, backups=[] if '--no-backups' in sys.argv else None)
            by = lambda x: sum(s['source'] == x for s in o); print(f'{y}-W{w:02d}: {len(o)} open slots, {by("painting")} paintings, {by("backup")} backups, {by("shortage")} short', '|', ' '.join(f"{s['channel'][:2]}:{s.get('art_id', '-')}" for s in o))
        sys.exit(0)
    out, _ = plan(sys.argv[1], st, fail=set(filter(None, (arg('--fail') or '').split(','))))
    if arg('--json'): json.dump(out, open(arg('--json'), 'w'), indent=1)
    for s in out:
        print(f"{s['when'][:16]} {s['channel']:<10}{s['layout']:<10}{s['source']:<9}", f"{s['art_id']} / {s.get('track') or 'silent'} / {', '.join(s['guides'][:3])}" if s['source'] == 'painting' else s.get('backup') or '', f"[{s['why']}]" if s.get('why') else '')
    no = unusable(st, sys.argv[1], set(filter(None, (arg('--fail') or '').split(','))) | (st.damaged() if st else set()))
    for i, why in no.items(): print(f'NOT USABLE AS WRITTEN {i}: {why}. Its slot is planned again above; in a test, leave its pair out of the read.')
    for w in (written(st) if st else []):
        if w['id'].startswith(sys.argv[1]) and w['id'] not in no: print(f"{w['when'].isoformat()[:16]} {w['channel']:<10}{w['layout']:<10}written  {w['art_id']} / {w['track']} / {w['guide']}  (written: {w['id']})")
    sys.exit(5 if any(s['source'] == 'shortage' for s in out) else 0)
