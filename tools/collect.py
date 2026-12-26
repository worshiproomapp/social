"""Take one reading of every sent post into the private store. Reads a Buffer listing, never calls Buffer, never touches a post.

    python3 tools/collect.py <listing.json> --run daily|weekly|recovery|health [--at <ISO UTC>]

listing: `list_posts` status sent with includeMetrics, the last 40 days, as the connector saved it. Writes, in <store>/analytics/:
  ledger.csv          one row per post per Buffer refresh, with the exact time measured and the post's age then. Running twice adds nothing.
  snapshots/<day>.json  ids, times and metrics only (no captions). null = Buffer did not give it; 0 = Buffer said zero.
  runs.csv            when we looked, what came back, and whether Buffer's numbers were fresh
Prints which posts still need their day-3, day-14 or day-30 reading and which missed it for good. Exit 4 = numbers look stale or absent.
"""
import csv, datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger, private, readings as RD
from reconcile import nodes_from
START = '2026-12-26'   # daily collection begins; earlier posts were read weekly


def due(now, rows=None, sent=()):
    """(waiting, missed): posts in or past a reading window without a reading."""
    R = RD.readings(rows); wait, miss = [], []
    for i, ch, s in sent:
        if s[:10] < START: continue
        age = (now - ledger.ts(s)).total_seconds() / 86400
        for d, (a, b) in RD.WINDOWS.items():
            if (d == 30 and ch != 'pinterest') or (d == 3 and ch == 'pinterest') or (R.get(i) or {'day': {}})['day'].get(d): continue
            if a <= age <= b: wait.append((i, ch, d, round(age, 1)))
            elif age > b: miss.append((i, ch, d, round(age, 1)))
    return wait, miss


def collect(path, at, run):
    N = [n for n in nodes_from(path) if n.get('status') == 'sent']
    if not N: raise SystemExit('no sent posts in the listing; nothing recorded')
    if not any(n.get('metrics') for n in N): raise SystemExit('the listing has no metrics (includeMetrics was off, or the permission is gone); nothing recorded')
    got = ledger.append(path, at)
    slim = [dict(id=n['id'], channel=n['channelService'], sentAt=n.get('sentAt') or n['dueAt'], metricsUpdatedAt=n.get('metricsUpdatedAt'), metrics={m['type']: m.get('value') for m in n['metrics']} if n.get('metrics') else None) for n in N]
    f = private.home('snapshots', at[:10] + '.json'); os.makedirs(os.path.dirname(f), exist_ok=True); keep = {}
    if os.path.exists(f):
        with open(f) as h: keep = {p['id']: p for p in json.load(h)['posts']}
    for p in slim:
        if p['metrics'] or p['id'] not in keep: keep[p['id']] = p
    with open(f, 'w') as h: json.dump(dict(taken_at=at, posts=sorted(keep.values(), key=lambda p: (p['sentAt'], p['id']))), h, separators=(',', ':'))
    now = ledger.ts(at); newest = max((n['metricsUpdatedAt'] for n in N if n.get('metricsUpdatedAt')), default=None); lag = round((now - ledger.ts(newest)).total_seconds() / 3600, 1) if newest else None
    stale = lag is None or lag > 48; f = private.home('runs.csv'); new = not os.path.exists(f)
    with open(f, 'a', newline='') as h:
        w = csv.writer(h)
        if new: w.writerow(['at', 'run', 'posts', 'without_metrics', 'rows_added', 'newest_numbers', 'hours_old', 'state'])
        w.writerow([at, run, len(N), sum(not n.get('metrics') for n in N), got['added'], newest or '', '' if lag is None else lag, 'stale' if stale else 'ok'])
    wait, miss = due(now, sent=[(p['id'], p['channel'], p['sentAt']) for p in slim])
    for label, xs in (('still to read', wait), ('missed for good (report as "not read")', miss)): print(f'{label}: {len(xs)}', *[f'\n  {ch} {i} day {d} (now day {a})' for i, ch, d, a in xs])
    print(f'collected {len(N)} posts, Buffer numbers {lag} h old' + (': STALE' if stale else '')); return 4 if stale else 0


if __name__ == '__main__':
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    sys.exit(collect(sys.argv[1], arg('--at') or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), arg('--run', 'by hand')))
