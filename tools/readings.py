"""Every post read at the same ages: day 3 (2 to 5 days old), day 14 (12 to 17) and, for pins, day 30 (28 to 35).

    python3 tools/readings.py [--json]        table of every post since 2026-12-01, from the private ledger

The ledger holds many observations of a post; this picks the one closest to the target age, and marks it late when it is further off than ON_TIME. A post with no observation in the
window has no reading: it is shown as "not read", never as zero and never filled in from another age. A metric Buffer does not
return for a network is "n/a" (TikTok: saves, follows; Instagram: follows on some Reels only; nobody: retention, completion, replays).
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import private
from private import ROOT
WINDOWS = {3: (2.0, 5.0), 14: (12.0, 17.0), 30: (28.0, 35.0)}
ON_TIME = {3: .75, 14: 1.0, 30: 2.0}   # further from the target age than this, a reading is marked late
NEVER = {'tiktok': ('saves', 'follows'), 'instagram': (), 'pinterest': ('shares', 'follows')}
num = lambda v: None if v in (None, '') else float(v)


def ledger(path=None):
    with open(path or private.home('ledger.csv')) as f: return list(csv.DictReader(f))


def readings(rows=None, since='2026-12-01'):
    out = {}
    for r in rows if rows is not None else ledger():
        if r['sent_at'][:10] < since: continue
        k = r['buffer_id']; age = num(r['age_days']); p = out.setdefault(k, dict(id=r['post_id'] or k, channel=r['channel'], sent=r['sent_at'], meta=r, day={}, _d={}))
        if r['post_id']: p.update(id=r['post_id'], meta=r)
        for d, (a, b) in WINDOWS.items():
            if age is not None and a <= age <= b and abs(age - d) < p['_d'].get(d, 99):
                p['_d'][d] = abs(age - d); den = num(r['impressions']) if r['channel'] == 'pinterest' else max(num(r['reach']) or 0, 0) or num(r['views'])
                p['day'][d] = dict(age=age, on_time=abs(age - d) <= ON_TIME[d], reach=den, watch=num(r['averageTimeWatched']), **{m: None if m in NEVER[r['channel']] else num(r[c]) for m, c in (('likes', 'reactions'), ('comments', 'comments'), ('shares', 'shares'), ('saves', 'saves'), ('follows', 'follows'))})
    for p in out.values(): p.pop('_d')
    return out


def per100(n, d): return None if n is None or not d else 100 * n / d


if __name__ == '__main__':
    R = readings()
    if '--json' in sys.argv: print(json.dumps(R, indent=1)); sys.exit(0)
    f = lambda x: 'not read' if not x else f"{x['reach'] or 0:.0f} reached, " + ', '.join(f"{'n/a' if x[m] is None else int(x[m])} {m}" for m in ('likes', 'comments', 'shares', 'saves')) + (f", {x['watch']:.1f} s" if x['watch'] else '') + f" (day {x['age']}{'' if x['on_time'] else ', late'})"
    for p in sorted(R.values(), key=lambda p: (p['channel'], p['sent'])): print(p['channel'][:2], p['sent'][:10], p['id'], '| day 3:', f(p['day'].get(3)), '| day 14:', f(p['day'].get(14)), *(['| day 30:', f(p['day'].get(30))] if p['channel'] == 'pinterest' else []))
