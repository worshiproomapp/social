"""Coverage against the approved cadence, and a reserve plan for any real shortfall.

    python3 tools/coverage.py buffer.json [--now 2026-12-10T09:00:00-06:00] [--plan]

buffer.json: `list_posts` output (scheduled AND sent posts since the start of the current week), as for reconcile.py.

For each channel it counts posts per ISO week (Mon-Sun, America/Chicago) for the current week and the next one, and
compares the count with the target in content/cadence.json. A week is SHORT only when its count is below the target
minus any shortfall the week's pack declared on purpose (pack field "short": {"instagram": "why"}): an empty day the
cadence allows is never a gap. Fewer than 7 posts a week means some days are meant to be empty.

--plan proposes reserve posts (full schedule items, ready to append to content/schedules/reserve-used.json) to cover each shortfall, never more than the shortfall, and only when every rule holds:
  - the reserve post has been visible on the reserve preview for at least `veto_days` (5) before it would publish
    (ops/reserve-state.json "visible_since"), so the review window still applies to emergency posts;
  - it publishes at least 24 h from now, on a day with no post on that channel, at the channel's usual time;
  - its guide hasn't run on that channel within 14 days either side, and the item wasn't used in the last 56 days;
  - the channel's Buffer queue stays at or under 10 scheduled posts.
  - it is an approved painted post, and its painting (35 days on the channel, 5 days across channels) and melody family
    (10 days on the channel) are free on that date.
When no backup fits, the slot is NOT filled with anything else: it is listed under `shortages` with its exact time and the
reason, stays open, and the run reports it (CLAUDE.md step 9).
Output: JSON {weeks, plan, shortages} on stdout. Exit 0 = no shortfall, 4 = shortfall (with or without a plan), 5 = at least
one slot has no suitable painted backup.
"""
import datetime as dt, glob, json, os, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from reconcile import nodes_from, retired

CAD = json.load(open(os.path.join(ROOT, 'content', 'cadence.json')))
TZ = ZoneInfo(CAD['timezone'])
GAP_DAYS, REUSE_DAYS = 14, 56


def local(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(TZ)


def week_start(d):
    d = d.astimezone(TZ)
    return (d - dt.timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def declared_short(monday):
    y, w, _ = monday.isocalendar()
    f = os.path.join(ROOT, 'content', 'packs', f'{y}-W{w:02d}.json')
    return json.load(open(f)).get('short', {}) if os.path.exists(f) else {}


def guide_dates():
    """(channel, guide) -> [local datetimes] from every committed schedule except the reserve's standby copy."""
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        if os.path.basename(f) == 'reserve.json': continue  # standby copies; reserve-used.json (real uses) counts
        for p in json.load(open(f)):
            if p.get('pulled'): continue
            out.setdefault((p['channel'], p.get('guide')), []).append(local(p['when']))
    return out


def verse_set(p):
    from illustrated.timeline import verses
    from illustrated.checks import caption_refs
    return verses((p.get('verses') or []) + caption_refs(p.get('caption', '')) + caption_refs(p.get('title') or ''))


def art_dates():
    """Every committed use of a painting or melody family (standby copies excluded)."""
    out = []
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json') or os.path.basename(f) == 'reserve.json': continue
        for p in json.load(open(f)):
            if p.get('pulled'): continue
            vs = verse_set(p)
            if p.get('art_id') or vs: out.append((p['channel'], p.get('arts') or p.get('art_id'), None if p['channel'] == 'pinterest' else p.get('family') or p.get('track'), local(p['when']), vs))
    return out


def blocked(r, ch, s, uses):
    """Why a backup cannot run in this slot, or None."""
    if retired(dict(r, when=s.isoformat())): return 'not an approved painted post'
    mine = verse_set(r)
    for u in uses:
        c, art, fam, d = u[:4]; gap = abs((d - s).total_seconds()) / 86400
        if mine and len(u) > 4 and mine & u[4] and gap < 42: return f"its passage is used {d.date()} on {c}"
        if art and r.get('art_id') in (art if isinstance(art, list) else [art]) and gap < (35 if c == ch else 5): return f"painting {r['art_id']} is used {d.date()} on {c}"
        if c == ch and fam and ch != 'pinterest' and fam in (r.get('family'), r.get('track')) and gap < 10: return f"its melody is used {d.date()}"
    return None


def open_creates(nodes):
    """Posts whose create was sent and never answered: they may exist, so their slot is taken until reconcile settles it."""
    from reconcile import reconcile as rec
    out = []
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.writes.json')):
        with open(f) as h: w = json.load(h)
        sp = f.replace('.writes.json', '.json')
        if not any(e.get('stage') == 'create-sent' for e in w.get('intents', {}).values()) or not os.path.exists(sp): continue
        with open(sp) as h: items = json.load(h)
        amb = rec(items, nodes, w)['ambiguous']
        out += [{'id': 'open-' + i['id'], 'channelService': i['channel'], 'status': 'unconfirmed', 'dueAt': i['when'], 'text': i['caption']} for i in items if i['id'] in amb]
    return out


def looks_empty(nodes, now):
    """An empty or partial listing must never look like an empty queue."""
    have = {n['id'] for n in nodes}; want = set()
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json') or os.path.basename(f) == 'reserve.json': continue
        with open(f) as h: want |= {p['buffer_id'] for p in json.load(h) if p.get('buffer_id') and not p.get('pulled') and local(p['when']) > now}
    return len(want) >= 3 and not (want & have)


def analyze(nodes, now, plan=False):
    weeks, proposals, shortages = [], [], []
    uses = art_dates()
    this = week_start(now)
    posts = [n for n in nodes if n.get('status') in ('scheduled', 'sent', 'sending') and n.get('dueAt')] + open_creates(nodes)
    queued = {ch: sum(1 for n in posts if n['channelService'] == ch and n['status'] == 'scheduled') for ch in CAD['channels']}
    state_p = os.path.join(ROOT, 'ops', 'reserve-state.json')
    state = json.load(open(state_p)) if os.path.exists(state_p) else {'visible_since': None}
    used_p = os.path.join(ROOT, 'content', 'schedules', 'reserve-used.json')
    state['used'] = [{'id': u['reserve_id'], 'when': u['when']} for u in (json.load(open(used_p)) if os.path.exists(used_p) else [])]
    reserve_p = os.path.join(ROOT, 'content', 'schedules', 'reserve.json')
    reserve = json.load(open(reserve_p)) if os.path.exists(reserve_p) else []
    gd = guide_dates()
    for k in range(2):
        mon = this + dt.timedelta(days=7 * k)
        short = declared_short(mon)
        transition = mon.date() < dt.date.fromisoformat(CAD['effective_from'])
        for ch, c in CAD['channels'].items():
            days = [local(n['dueAt']) for n in posts if n['channelService'] == ch and mon <= local(n['dueAt']) < mon + dt.timedelta(days=7)]
            target = c['per_week']
            if ch in short or transition: target = min(c['per_week'], len(days))  # a declared (or transition) week is judged on what it holds
            gap = max(0, target - len(days))
            weeks.append({'week': f"{mon.isocalendar()[0]}-W{mon.isocalendar()[1]:02d}", 'channel': ch, 'have': len(days), 'target': target,
                          'short_by': gap, 'declared_short': short.get(ch) or ('transition week' if transition else None)})
            if not (plan and gap): continue
            used_days = {d.date() for d in days}
            free = [mon + dt.timedelta(days=i) for i in range(7) if (mon + dt.timedelta(days=i)).date() not in used_days]
            hh, mm = map(int, c['time'].split(':'))
            slots = [d.replace(hour=hh, minute=mm) for d in free if d.replace(hour=hh, minute=mm) >= now + dt.timedelta(hours=24)]
            # prefer the free day farthest from that channel's other posts
            on = {'instagram': (1, 2, 3, 5), 'tiktok': (1, 2, 3, 4, 6)}.get(ch, range(7))   # the channel's usual days first
            slots.sort(key=lambda s: (s.weekday() not in on, -min([abs((s - d).total_seconds()) for d in days] or [1e9])))
            vis = dt.datetime.fromisoformat(state['visible_since']).astimezone(TZ) if state.get('visible_since') else None
            why = {}
            for s in slots:
                if gap == 0 or queued[ch] >= CAD['buffer_queue_cap']: break
                if not vis or s < vis + dt.timedelta(days=CAD['veto_days']): why[s] = 'the backups have not been reviewable for 5 days yet'; continue
                why[s] = 'every backup for this channel is used, resting or repeats a recent guide'
                for r in reserve:
                    if r['channel'] != ch or r.get('pulled') or any(p['id'] == r['id'] for p in proposals): continue
                    if any(u['id'] == r['id'] and abs((local(u['when']) - s).days) < REUSE_DAYS for u in state.get('used', [])): continue
                    if any(abs((d - s).days) < GAP_DAYS for d in gd.get((ch, r['guide']), [])): continue
                    b = blocked(r, ch, s, uses)
                    if b: why[s] = f"{r['id']}: {b}"; continue
                    use = dict(r, reserve_id=r['id'], id=f"{r['id']}@{s.date().isoformat()}", when=s.isoformat(),
                               when_label=s.strftime('%a %b %-d, %-I:%M %p CT'))
                    use.pop('buffer_id', None)
                    proposals.append(use)
                    gap -= 1; queued[ch] += 1; gd.setdefault((ch, r['guide']), []).append(s)
                    uses.append((ch, r.get('art_id'), None if ch == 'pinterest' else r.get('family'), s, verse_set(r))); why.pop(s, None)
                    break
            for s in [x for x in slots if x in why][:gap]:
                shortages.append({'channel': ch, 'when': s.isoformat(), 'why': why[s], 'status': 'open for review: needs a new painted post, never an old look'})
            if gap > len([x for x in slots if x in why]): shortages.append({'channel': ch, 'when': None, 'why': f"{gap} missing and " + ('the Buffer queue is full (10)' if queued[ch] >= CAD['buffer_queue_cap'] else 'not enough free days 24+ hours away this week'), 'status': 'open for review'})
    return {'now': now.isoformat(), 'queued': queued, 'weeks': weeks, 'plan': proposals, 'shortages': shortages}


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    now = dt.datetime.now(TZ)
    if '--now' in sys.argv:
        now = dt.datetime.fromisoformat(sys.argv[sys.argv.index('--now') + 1]).astimezone(TZ)
        args = [a for a in args if a != sys.argv[sys.argv.index('--now') + 1]]
    nodes = []
    for p in args: nodes += nodes_from(p)
    if looks_empty(nodes, now): raise SystemExit('the listing holds none of the posts we know are scheduled: list again, nothing was planned')
    res = analyze(nodes, now, '--plan' in sys.argv)
    print(json.dumps(res, indent=1))
    sys.exit(5 if res['shortages'] else 4 if any(w['short_by'] for w in res['weeks']) else 0)
