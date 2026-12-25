"""Plan a week of painted posts without anyone choosing by hand.

    python3 tools/illustrated/plan_week.py 2027-W02 [--fail Art1,Art2] [--no-store] [--json out.json]
    python3 tools/illustrated/plan_week.py --outlook 2027-W01 12        # how long the approved paintings last at this pace

For every open slot (content/cadence.json days, minus posts already scheduled or reserved in content/schedules/) it gives:
layout (on Instagram the running layout test decides), painting, soundtrack, and the guides free to link. Rules: one shared
eligibility rule (both approvals, season, weekday, never care or manual paintings), 35 days per painting and channel, 5 days
across channels, 10 days per melody family and channel, 14 days per guide and channel, the holds, and variety: not the same kind
of place or the same kind of music twice running. Backup paintings are kept out of ordinary weeks.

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
NOT_PLANNED = {'best-prayer-apps', 'is-worship-room-right-for-you', 'worship-room-vs-hallow', 'bible-verses-about-grief', 'prayer-for-grief', 'bible-verses-about-healing', 'prayer-for-healing'}


def written(st):
    """Posts already written in the private store for a coming pack (specs/ig-layout.json): their slots, paintings and guides are taken."""
    f = st and st.file('specs', 'ig-layout.json')
    if not f or not os.path.exists(f): return []
    d = json.load(open(f)); packs = {p['id'][:8] for p in d['posts']}
    out = []
    for k in sorted(packs):
        if os.path.exists(os.path.join(ROOT, 'content', 'schedules', k + '.json')): continue   # built: its own records count from here
        out += T.rows_for(dict(pack=k, illustrated=d['illustrated'], posts=[p for p in d['posts'] if p['id'].startswith(k)]), st, source='written')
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
        for d in (sorted(arms, key=NAMES.index) if arms else c['days']):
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
    places = {(st.comps.get(r['art_id']) or {}).get('place') for r in near}; kinds = {(st.scenes.get(r.get('track') or r['art_id']) or {}).get('music') for r in near[:1]}
    fams = {r['family'] for r in rows if r['channel'] == ch and r.get('family') and gap(r) < T.FAMILY}; best = None
    for a, sc in st.scenes.items():
        comp = st.comps.get(a) or {}
        ok, reason = eligible(st, a, when, ch)
        if a in bad: ok, reason = False, 'file missing or altered'
        elif a in keep: ok, reason = False, 'kept for the backup set'
        elif ok and layout in comp.get('avoid', []): ok, reason = False, f'not composed for {layout}'
        elif ok and any(r.get('art_id') == a and gap(r) < (T.PAINT_SAME if r['channel'] == ch else T.PAINT_CROSS) for r in rows): ok, reason = False, 'resting'
        if not ok: why[reason] = why.get(reason, 0) + 1; continue
        track = None
        if ch != 'pinterest':
            pool = [a] + sorted(t for t, x in st.scenes.items() if t != a and x.get('light') == sc.get('light') and not x.get('credit') and not x.get('care') and not x.get('occasion') and x.get('track'))
            pool = [t for t in pool if t not in bad and st.scenes[t]['family'] not in fams]
            if not pool: why['no soundtrack free'] = why.get('no soundtrack free', 0) + 1; continue
            fresh = [t for t in pool if st.scenes[t].get('music') not in kinds]; track = a if a in fresh else (fresh or pool)[0] if st.scenes[a]['family'] in fams else a
        ago = min([gap(r) for r in rows if r.get('art_id') == a] or [999]); used = sum(r.get('art_id') == a for r in rows)
        score = (comp.get('place') in places, used, sc['guide'] not in free, -min(ago, 400), hashlib.sha256((ch + when + a).encode()).hexdigest())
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
    rows += [w for w in written(st) if w['id'] not in {r['id'] for r in rows}]
    backups = J('content', 'schedules', 'reserve.json') if backups is None else backups; keep = {b.get('art_id') for b in backups}
    bad = set(fail) | (st.damaged() if st else set()); out, last = [], {}
    for s in slots(week, cad, exps, rows):
        ch, when = s['channel'], s['when']; d = dt.datetime.fromisoformat(when)
        if s['experiment']: layout = s['experiment'][1]
        elif ch == 'pinterest': layout = 'pin'
        else:
            n = lambda L: sum(r['channel'] == ch and r.get('layout') == L and abs((r['when'] - d).days) < 15 for r in rows); prev = max([r for r in rows if r['channel'] == ch and r['when'] < d and r.get('layout')], key=lambda r: r['when'], default={}).get('layout')
            layout = min([L for L in cad['look']['layouts'][ch] if L != prev], key=n)
        got, why = choose(st, s, layout, rows, keep, bad, holds, week) if st else (None, 'the private art store is unavailable')
        item = dict(channel=ch, when=when, layout=layout, experiment=dict(name=s['experiment'][0], arm=s['experiment'][1]) if s['experiment'] else None)
        if got: item.update(source='painting', **got); art, tr, fam, guide = got['art_id'], got['track'], st.family(got['track']) if got['track'] else None, got['guides'][0]
        else:
            uses = [(r['channel'], r['art_id'], r['family'], r['when'], r['verses']) for r in rows if r.get('art_id') or r['verses']]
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
    for w in (written(st) if st else []):
        if w['id'].startswith(sys.argv[1]): print(f"{w['when'].isoformat()[:16]} {w['channel']:<10}{w['layout']:<10}written  {w['art_id']} / {w['track']} / {w['guide']}  (specs/ig-layout.json {w['id']})")
    sys.exit(5 if any(s['source'] == 'shortage' for s in out) else 0)
