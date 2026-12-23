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
Output: JSON {weeks: [...], plan: [...]} on stdout. Exit 0 = no shortfall, 4 = shortfall (with or without a plan).
"""
import datetime as dt, glob, json, os, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from reconcile import nodes_from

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


def analyze(nodes, now, plan=False):
    weeks, proposals = [], []
    this = week_start(now)
    posts = [n for n in nodes if n.get('status') in ('scheduled', 'sent', 'sending') and n.get('dueAt')]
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
            slots.sort(key=lambda s: -min([abs((s - d).total_seconds()) for d in days] or [1e9]))
            vis = dt.datetime.fromisoformat(state['visible_since']).astimezone(TZ) if state.get('visible_since') else None
            for s in slots:
                if gap == 0 or queued[ch] >= CAD['buffer_queue_cap']: break
                if not vis or s < vis + dt.timedelta(days=CAD['veto_days']): continue
                for r in reserve:
                    if r['channel'] != ch or r.get('pulled') or any(p['id'] == r['id'] for p in proposals): continue
                    if any(u['id'] == r['id'] and abs((local(u['when']) - s).days) < REUSE_DAYS for u in state.get('used', [])): continue
                    if any(abs((d - s).days) < GAP_DAYS for d in gd.get((ch, r['guide']), [])): continue
                    use = dict(r, reserve_id=r['id'], id=f"{r['id']}@{s.date().isoformat()}", when=s.isoformat(),
                               when_label=s.strftime('%a %b %-d, %-I:%M %p CT'))
                    use.pop('buffer_id', None)
                    proposals.append(use)
                    gap -= 1; queued[ch] += 1; gd.setdefault((ch, r['guide']), []).append(s)
                    break
    return {'now': now.isoformat(), 'queued': queued, 'weeks': weeks, 'plan': proposals}


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    now = dt.datetime.now(TZ)
    if '--now' in sys.argv:
        now = dt.datetime.fromisoformat(sys.argv[sys.argv.index('--now') + 1]).astimezone(TZ)
        args = [a for a in args if a != sys.argv[sys.argv.index('--now') + 1]]
    nodes = []
    for p in args: nodes += nodes_from(p)
    res = analyze(nodes, now, '--plan' in sys.argv)
    print(json.dumps(res, indent=1))
    sys.exit(4 if any(w['short_by'] for w in res['weeks']) else 0)
