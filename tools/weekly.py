"""The facts of the week, computed, so the Wednesday report argues from numbers and never from memory.

    python3 tools/weekly.py ops/buffer-<date>.json [--now <ISO>] [--out <store>/analytics/reports/<date>-facts.md]

Input: a Buffer listing with scheduled and recent sent posts. Numbers come from the private ledger at day 3 (pins: day 14), so weeks compare fairly.
It never writes a conclusion: the run adds what we learned, what is uncertain and the next change (content/improvement.md).
"""
import csv, datetime as dt, json, os, statistics as st, sys
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import private, readings as RD
from ledger import schedule_index
from reconcile import nodes_from
ROOT = RD.ROOT; TZ = ZoneInfo('America/Chicago'); CH = ('tiktok', 'instagram', 'pinterest')
t = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(TZ)
med = lambda v: st.median(v) if v else None
f = lambda x, d=0: 'n/a' if x is None else f'{x:.{d}f}'


def gained(rows, now, days=7):
    """Impressions all pins gained in the last days, from the cumulative ledger: {post: gain}. A pin first read inside the period counts from 0."""
    a = now - dt.timedelta(days=days); seen = {}
    for r in rows:
        if r['channel'] == 'pinterest' and r['impressions'] != '' and t(r['measured_at']) <= now: seen.setdefault(r['buffer_id'], []).append((t(r['measured_at']), float(r['impressions']), r))
    out = {}
    for i, v in seen.items():
        v.sort(key=lambda x: x[0]); before = [x for x in v if x[0] <= a]; out[i] = (v[-1][1] - (before[-1][1] if before else 0), v[-1][2], before[-1][0] if before else None)
    return out


def group(ps, day=3):
    """Medians and pooled rates for a set of posts at one age, with the counts they stand on."""
    xs = [p['day'][day] for p in ps if p['day'].get(day)]; reach = sum(x['reach'] or 0 for x in xs)
    tot = {m: (None if all(x[m] is None for x in xs) else sum(x[m] or 0 for x in xs)) for m in ('likes', 'comments', 'shares', 'saves', 'follows')}
    return dict(n=len(xs), late=sum(not x['on_time'] for x in xs), unread=len(ps) - len(xs), reach=reach, median=med([x['reach'] or 0 for x in xs]), watch=med([x['watch'] for x in xs if x['watch']]), tot=tot)


def facts(nodes, now, rows=None, labels=None):
    R = RD.readings(rows); wk = now.date() - dt.timedelta(days=7); by, _ = schedule_index(); L = []
    sent = sorted((n for n in nodes if n['status'] == 'sent' and wk <= t(n.get('sentAt') or n['dueAt']).date()), key=lambda n: n['dueAt']); nxt = sorted((n for n in nodes if n['status'] == 'scheduled'), key=lambda n: n['dueAt'])
    name = lambda n: (lambda p: f"{p.get('id', n['id'])}: {' '.join((p.get('hook') or '').replace('|', ' ').split()) or n['text'][:50]}")(by.get(n['id'], {}))
    have = min([t(n.get('sentAt') or n['dueAt']).date() for n in nodes if n['status'] == 'sent'], default=None)
    if have is None or have > wk: L += [f'_The listing starts {have}; posts between {wk} and then are not shown. List sent posts eight days back._', '']
    L += ['## Published in the last seven days', ''] + ([f"- {t(n.get('sentAt') or n['dueAt']):%a %b %-d}, {n['channelService']}, {name(n)}" for n in sent] or ['- nothing']) + ['', '## Scheduled next', ''] + ([f"- {t(n['dueAt']):%a %b %-d %-I:%M %p}, {n['channelService']}, {name(n)}" for n in nxt] or ['- nothing']) + ['']
    L += ['## This week against before (each post read at day 3)', '', 'Week = posts 3 to 10 days old. Before = the week before that. Baseline = the four weeks before both. A difference is a description, not a cause.', '', '| Channel | Period | Posts read | Reached | Median reach | Median watch | Likes | Comments | Shares | Saves | Per 100 reached: all responses | Shares | Saves |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    ago = lambda p: (now - t(p['sent'])).total_seconds() / 86400
    for ch in CH[:2]:
        for label, a, b in (('week', 3, 10), ('before', 10, 17), ('baseline', 17, 45)):
            g = group([p for p in R.values() if p['channel'] == ch and a <= ago(p) < b]); T = g['tot']
            L.append(f"| {ch} | {label} | {g['n']}" + (f" (+{g['unread']} not read)" if g['unread'] else '') + (f" ({g['late']} late)" if g['late'] else '') + f" | {g['reach']:.0f} | {f(g['median'])} | {f(g['watch'], 2)}{' s' if g['watch'] else ''} | " + ' | '.join(f(T[m]) for m in ('likes', 'comments', 'shares', 'saves')) + f" | {f(RD.per100(sum(v or 0 for m, v in T.items() if m != 'follows') if g['n'] else None, g['reach']), 1)} | {f(RD.per100(T['shares'], g['reach']), 1)} | {f(RD.per100(T['saves'], g['reach']), 1)} |")
    G = gained(rows if rows is not None else RD.ledger(), now); tot = sum(x[0] for x in G.values()); top = sorted(G.values(), key=lambda x: -x[0])[:3]
    L += ['', '## Pinterest (a slow search engine: pins are read at day 14 and day 30, never day 3)', '', f'- All {len(G)} pins together gained {tot:.0f} impressions ' + (f'between {min(x[2] for x in G.values() if x[2]):%b %-d} and {now:%b %-d}' if any(x[2] for x in G.values()) else 'so far') + '. Most: ' + ('; '.join(f"{r['post_id'] or 'a pin made by hand on ' + r['sent_at'][:10]} (+{g:.0f})" for g, r, _ in top if g) or 'none')]
    for label, a, b in (('newest pins with a day-14 reading', 14, 28), ('the pins before those', 28, 42)):
        g = group([p for p in R.values() if p['channel'] == 'pinterest' and a <= ago(p) < b], 14); L.append(f"- Day 14, {label}: {g['n']} read, median {f(g['median'], 1)} impressions, {f(g['tot']['saves'])} saves")
    L += ['', '## Best and worst this week', '']
    for ch in ('tiktok', 'instagram'):
        ps = [p for p in R.values() if p['channel'] == ch and 3 <= ago(p) < 10 and p['day'].get(3) and p['day'][3]['reach']]
        if len(ps) < 2: L.append(f'- {ch}: fewer than two posts with a day-3 reading'); continue
        act = lambda p: sum(p['day'][3][m] or 0 for m in ('likes', 'comments', 'shares', 'saves')); ps.sort(key=lambda p: (act(p), p['day'][3]['reach']))
        for w, p in (('best', ps[-1]), ('worst', ps[0])): x = p['day'][3]; L.append(f"- {ch} {w}: {p['id']}{(' "' + p['meta']['hook'] + '"') if p['meta'].get('hook') else ''}, {act(p):.0f} responses from {x['reach']:.0f} reached, {f(x['shares'])} shares, {f(x['watch'], 1)} s watched")
    talk = [p for p in R.values() if ago(p) < 14 and any((d.get('comments') or 0) or (d.get('shares') or 0) for d in p['day'].values())]
    L += ['', '## People who did more than like it (14 days)', ''] + ([f"- {p['channel']}, {p['id']}: " + ', '.join(f"{'n/a' if all(d.get(m) is None for d in p['day'].values()) else int(max(d.get(m) or 0 for d in p['day'].values()))} {m}" for m in ('comments', 'shares', 'saves')) for p in talk] or ['- none read yet'])
    fl = private.home('followers.csv'); fr = list(csv.DictReader(open(fl))) if os.path.exists(fl) else []
    L += ['', '## Followers', '']
    for ch in ('tiktok', 'instagram', 'pinterest'):
        v = sorted((r for r in fr if r['channel'] == ch), key=lambda r: r['date']); L.append(f"- {ch}: " + (f"{v[-1]['followers']} on {v[-1]['date']}" + (f" ({int(v[-1]['followers']) - int(v[-2]['followers']):+d} since {v[-2]['date']})" if len(v) > 1 else '') if v else 'not available (Buffer does not return totals; nobody has written one down in analytics/followers.csv)'))
    ig = [d['follows'] for p in R.values() if p['channel'] == 'instagram' and ago(p) < 30 for d in [p['day'].get(14) or p['day'].get(3) or {}] if d.get('follows') is not None]
    L.append(f"- Instagram follows credited to Reels, last 30 days: {sum(ig):.0f}, reported on {len(ig)} Reels; missing on the others is not zero")
    L += ['', '## By what the viewer saw (since Dec 26, day 3; patterns to test, never proof)', '']
    P = [p for p in R.values() if p['sent'][:10] >= '2026-12-26' and p['day'].get(3) and p['channel'] != 'pinterest']; any_ = False
    for k in ('opening', 'emotion', 'cta', 'music', 'tone', 'setting', 'layout'):
        g = {}
        for p in P:
            if p['meta'].get(k): g.setdefault((p['channel'], p['meta'][k]), []).append(p['day'][3])
        for (ch, v), xs in sorted(g.items()):
            if len(xs) >= 8: any_ = True; r = sum(x['reach'] or 0 for x in xs); L.append(f"- {ch}, {k} = {v}: {len(xs)} posts, {r:.0f} reached, {f(RD.per100(sum(x['shares'] or 0 for x in xs), r), 1)} shares per 100, median {f(med([x['watch'] for x in xs if x['watch']]), 1)} s")
    if not any_: L.append('- nothing yet: a group is shown from 8 posts')
    import disclosure
    D = disclosure.rows_now() if labels is None else labels
    L += ['', '## AI disclosure and results (painted posts since Dec 26, day 3)', '', 'Three separate facts: what our rule intended, what Buffer submitted, and what viewers could see on the live post. Unknown means nobody could verify it; a switched-off flag never counts as "no label seen". A description only: the groups differ in painting, sound and day, so a gap is never proof that a label caused it. Recommendation eligibility is not available from Buffer.', '']
    for title, key in (('Visible on the platform', 'visible'), ('Submitted by Buffer', 'submitted'), ('Intended by us', 'intended')):
        L += [f'**{title}**', '']
        for ch in CH[:2]:
            g0 = {}
            for i, p in R.items():
                if p['channel'] == ch and p['sent'][:10] >= '2026-12-26' and by.get(i, {}).get('art_id'): g0.setdefault((D.get(i) or {}).get(key) or 'unknown', []).append(p)
            for v, ps in sorted(g0.items()):
                g = group(ps); T = g['tot']; every = [x for m, x in T.items() if m != 'follows' and x is not None]
                L.append(f"- {ch}, {v}: {len(ps)} posts, {g['n']} read" + (f", {g['reach']:.0f} reached, median watch {f(g['watch'], 1)} s, " + ', '.join(f"{f(T[m])} {m}" for m in ('likes', 'comments', 'shares', 'saves')) + f", {f(RD.per100(sum(every), g['reach']) if every else None, 1)} responses per 100 reached" if g['n'] else '') + (' (too few to compare)' if g['n'] < 8 else ''))
        L.append('')
    L += ['', '## Not available from here', '', '- TikTok saves and follows, retention curves, completion, replays, profile visits, bio-link taps, Pinterest outbound clicks. Missing is not zero.', '- Website visits: Cloudflare Web Analytics, the owner only. Waitlist signups by page: the twice-monthly health check.']
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    now = t(sys.argv[sys.argv.index('--now') + 1]) if '--now' in sys.argv else dt.datetime.now(TZ); out = facts(nodes_from(sys.argv[1]), now)
    
    if '--out' in sys.argv: open(private.out(sys.argv[sys.argv.index('--out') + 1]), 'w').write(out)
    print(out)
