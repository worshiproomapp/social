"""Performance analysis with denominators and sample-size rules.

    python3 tools/analyze.py metrics/2026-12-01.json [--out content/reports/2026-12-01.md]

Input: a JSON list of Buffer post nodes from `list_posts` (status sent, includeMetrics true), saved as-is.
It joins each post to its pack entry in content/schedules/*.json by media URL and channel, so every row
carries post id, purpose, format, topic (guide) and experiment arm.

Rules it enforces (so a quiet month never turns into a confident rewrite):
  - Too early: TikTok/Instagram posts under 3 days old, Pinterest pins under 30 days old, are listed but
    excluded from comparisons. Pinterest distribution builds over weeks to months.
  - Every rate shows its denominator ("4 saves / 210 reach = 1.9 per 100").
  - A comparison is a FINDING only when each group has >= MIN_POSTS posts and >= MIN_DENOM total reach
    (impressions on Pinterest) and the rates differ by >= 1.5x. Anything less is a HYPOTHESIS to test.
"""
import json, os, sys, glob, datetime as dt
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_POSTS, MIN_DENOM, RATIO = 4, 300, 1.5
TOO_EARLY = {'tiktok': 3, 'instagram': 3, 'pinterest': 30}


def _utc(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(dt.timezone.utc).replace(second=0, microsecond=0)


def load_schedule():
    idx = {}
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        for p in json.load(open(f)):
            urls = [p['url']] if p.get('url') else [i['url'] for i in p.get('images', [])]
            for u in urls: idx[(p['channel'], os.path.basename(u))] = p
            # Buffer re-hosts TikTok videos under its own URL, so also index by channel + scheduled time
            if p.get('when'): idx[(p['channel'], _utc(p['when']))] = p
    return idx


def metric(node, *types):
    m = {x['type']: x['value'] for x in node.get('metrics') or []}
    for t in types:
        if t in m and m[t] is not None: return m[t]
    for k, v in m.items():  # e.g. averageWatchTime / avgWatchTime
        if any(t.lower() in k.lower() for t in types) and v is not None: return v
    return None


def rows(nodes, now):
    sched = load_schedule()
    out = []
    for n in nodes:
        n = n.get('node', n)
        ch = n.get('channelService')
        src = [a.get('source', '') for a in n.get('assets') or []]
        p = next((sched[(ch, os.path.basename(s))] for s in src if (ch, os.path.basename(s)) in sched), None)
        if p is None and n.get('dueAt'): p = sched.get((ch, _utc(n['dueAt'])), {})
        p = p or {}
        sent = dt.datetime.fromisoformat((n.get('sentAt') or n['dueAt']).replace('Z', '+00:00'))
        age = (now - sent).total_seconds() / 86400
        kind = p.get('kind') or ('video' if any(s.endswith('.mp4') for s in src) else ('carousel' if len(src) > 1 else 'image'))
        denom = metric(n, 'impressions') if ch == 'pinterest' else (metric(n, 'reach') or metric(n, 'views'))  # TikTok sometimes reports reach 0 with views > 0
        out.append(dict(id=p.get('id', n['id']), channel=ch, kind=kind, purpose=p.get('purpose', '?'), topic=p.get('guide', '?'),
                        arm=(p.get('experiment') or {}).get('arm'), exp=(p.get('experiment') or {}).get('name'),
                        sent=sent.date().isoformat(), age=round(age, 1), early=age < TOO_EARLY.get(ch, 3),
                        denom=denom or 0, saves=metric(n, 'saves') or 0, shares=metric(n, 'shares') or 0,
                        comments=metric(n, 'comments') or 0, likes=metric(n, 'reactions', 'likes') or 0,
                        clicks=metric(n, 'outboundClicks', 'linkClicks') , closeups=metric(n, 'clicks') if ch == 'pinterest' else None,
                        follows=metric(n, 'follows'), watch=metric(n, 'averageTimeWatched', 'averageWatchTime', 'avgWatchTime'), seconds=p.get('seconds')))
    return out


def rate(num, den, per=100):
    return None if not den else num / den * per


def fmt(num, den, label, per=100):
    return f"{num} {label} / {den} = {rate(num, den, per):.1f} per {per}" if den else f"{num} {label} / 0 (no denominator)"


def compare(rs, key, num, label):
    groups = defaultdict(list)
    for r in rs:
        if r[key] not in (None, '?'): groups[r[key]].append(r)
    if len(groups) < 2: return []
    lines, rates = [], {}
    for g, items in sorted(groups.items()):
        n, d = sum(r[num] or 0 for r in items), sum(r['denom'] for r in items)
        rates[g] = (rate(n, d), len(items), d)
        lines.append(f"  - {g}: {len(items)} posts, {fmt(n, d, label)}")
    ok = all(c >= MIN_POSTS and d >= MIN_DENOM for _, c, d in rates.values())
    vals = sorted((v for v, _, _ in rates.values() if v is not None), reverse=True)
    strong = ok and len(vals) >= 2 and vals[-1] > 0 and vals[0] / vals[-1] >= RATIO
    tag = 'PRELIMINARY FINDING (replicate before adopting)' if strong else 'HYPOTHESIS (sample too small or gap too narrow; keep testing)'
    return [f"- {label} by {key}: {tag}"] + lines


def watch_compare(rs):
    """Video arms on several measures at once. 'Watched %' is average watch time divided by video length: it is NOT a
    completion rate (Buffer doesn't report one), and shorter videos raise it mechanically, so it never decides alone."""
    groups = defaultdict(list)
    for r in rs:
        if r['arm'] and r['kind'] == 'video': groups[r['arm']].append(r)
    if len(groups) < 2: return []
    out, stats = [], {}
    for a, items in sorted(groups.items()):
        w = [r['watch'] for r in items if r['watch'] is not None]
        pct = [r['watch'] / r['seconds'] for r in items if r['watch'] is not None and r['seconds']]
        den = sum(r['denom'] for r in items)
        stats[a] = dict(n=len(items), watch=sum(w) / len(w) if w else None, den=den,
                        likes=rate(sum(r['likes'] for r in items), den), shares=rate(sum(r['shares'] for r in items), den),
                        reach=den / len(items))
        st = stats[a]
        out.append(f"  - {a}: {st['n']} posts; avg watch {st['watch']:.2f} s" if st['watch'] is not None else f"  - {a}: {st['n']} posts; avg watch n/a")
        out[-1] += (f"; watched {sum(pct) / len(pct) * 100:.0f}% of length on average (not completion)" if pct else '') + \
                   f"; reach {st['reach']:.0f} per post; likes {fmt(sum(r['likes'] for r in items), den, 'likes')}; shares {fmt(sum(r['shares'] for r in items), den, 'shares')}"
    ok = all(v['n'] >= MIN_POSTS and v['den'] >= MIN_DENOM for v in stats.values())
    tag = 'comparison of creative systems (several variables changed at once): ' + ('enough posts for a PRELIMINARY read; replicate before adopting' if ok else
          f'HYPOTHESIS ONLY (fewer than {MIN_POSTS} posts or {MIN_DENOM} reach per arm)')
    return [f"- video arms: {tag}"] + out


SYSTEM_RULES = {  # registered decision rules for creative-system comparisons (content/experiments.json "decision")
    'tt-system': dict(control='current', treatment='payoff'),
}


def _med(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2)


def system_decision(er, exp):
    """Apply a registered system rule: the treatment wins only if its average watch seconds are not worse than the
    control's AND it is >= RATIO better on reach per post or on (likes + shares) per 100 reached. Shows raw counts,
    medians, ranges, pooled rates and the ratio with the treatment's biggest post removed. Never invents a multiplier
    from a zero baseline or from fewer than 3 interactions."""
    rule = SYSTEM_RULES.get(exp)
    if not rule: return []
    A = {k: [r for r in er if r['arm'] == rule[k] and r['kind'] == 'video'] for k in ('control', 'treatment')}
    L = [f"- decision rule for {exp} ({rule['treatment']} vs {rule['control']}): treatment must hold average watch seconds AND be {RATIO}x on reach per post or (likes+shares) per 100 reached"]
    def stats(items):
        den = sum(r['denom'] for r in items); inter = sum((r['likes'] or 0) + (r['shares'] or 0) for r in items)
        w = [r['watch'] for r in items if r['watch'] is not None]; reach = [r['denom'] for r in items]
        return dict(n=len(items), den=den, inter=inter, watch=(sum(w) / len(w)) if w else None, wmed=_med(w), wr=(min(w), max(w)) if w else None,
                    rpp=den / len(items) if items else None, rmed=_med(reach), rr=(min(reach), max(reach)) if reach else None, ipr=rate(inter, den))
    S = {k: stats(v) for k, v in A.items()}
    for k in ('control', 'treatment'):
        s = S[k]
        if not s['n']: L.append(f"  - {rule[k]}: no judgeable posts yet"); continue
        L.append(f"  - {rule[k]}: {s['n']} posts, {s['den']} reach; reach per post {s['rpp']:.0f} (median {s['rmed']:.0f}, range {s['rr'][0]}-{s['rr'][1]}); "
                 + (f"avg watch {s['watch']:.2f} s (median {s['wmed']:.2f}, range {s['wr'][0]:.2f}-{s['wr'][1]:.2f}); " if s['watch'] is not None else 'avg watch n/a; ')
                 + f"likes+shares {s['inter']} / {s['den']} = {s['ipr'] if s['ipr'] is not None else 'n/a'} per 100")
    c, t = S['control'], S['treatment']
    eligible = all(x['n'] >= MIN_POSTS and x['den'] >= MIN_DENOM for x in (c, t))
    if not eligible:
        L.append(f"  - verdict: INSUFFICIENT EVIDENCE (needs {MIN_POSTS}+ posts and {MIN_DENOM}+ reach per arm)"); return L
    holds = c['watch'] is not None and t['watch'] is not None and t['watch'] >= c['watch']
    reach_ratio = t['rpp'] / c['rpp'] if c['rpp'] else None
    inter_ratio = (t['ipr'] / c['ipr']) if (c['ipr'] and c['inter'] >= 3 and t['inter'] >= 3) else None
    wins = holds and ((reach_ratio or 0) >= RATIO or (inter_ratio or 0) >= RATIO)
    big = max(A['treatment'], key=lambda r: r['denom']); rest = [r for r in A['treatment'] if r is not big]
    loo = (sum(r['denom'] for r in rest) / len(rest)) / c['rpp'] if rest and c['rpp'] else None
    L.append(f"  - ratios: reach per post {reach_ratio:.2f}x; (likes+shares) per 100 " + (f"{inter_ratio:.2f}x" if inter_ratio else 'not computed (zero baseline or under 3 interactions)')
             + (f"; reach ratio without the treatment's biggest post {loo:.2f}x" if loo else ''))
    L.append('  - verdict: ' + ('PRELIMINARY FINDING for ' + rule['treatment'] + ' (replicate before adopting)' if wins else
                               'NO WIN for ' + rule['treatment'] + (' (watch time fell)' if not holds else f' (gap under {RATIO}x)')))
    return L


def report(rs):
    L = [f"# Performance report, {dt.date.today().isoformat()}", '',
         f"Rules: a PRELIMINARY FINDING needs >= {MIN_POSTS} posts and >= {MIN_DENOM} reach/impressions per group and a >= {RATIO}x gap; it is adopted only after a replication agrees (content/experiments.json). "
         f"Too early: TikTok/Instagram < 3 days, Pinterest < 30 days.", '']
    for ch in ('tiktok', 'instagram', 'pinterest'):
        cr = [r for r in rs if r['channel'] == ch]
        if not cr: continue
        ready = [r for r in cr if not r['early']]
        den = 'impressions' if ch == 'pinterest' else 'reach'
        L += [f"## {ch.title()}: {len(cr)} posts ({len(ready)} old enough to judge)", '']
        for r in sorted(cr, key=lambda r: r['sent']):
            bits = [f"{r['denom']} {den}", f"saves {r['saves']}", f"shares {r['shares']}", f"comments {r['comments']}", f"likes {r['likes']}"]
            if r['closeups'] is not None: bits.append(f"pin clicks {r['closeups']} (closeups, not site visits)")
            if r['clicks'] is not None: bits.append(f"outbound clicks {r['clicks']}")
            if r['follows'] is not None: bits.append(f"follows {r['follows']}")
            if r['watch'] is not None:
                bits.append(f"avg watch {r['watch']}s" + (f" of {r['seconds']:.0f}s ({r['watch'] / r['seconds'] * 100:.0f}%)" if r['seconds'] else ''))
            L.append(f"- {r['sent']} {r['id']} [{r['kind']}, {r['purpose']}, {r['topic']}{', arm ' + r['arm'] if r['arm'] else ''}]"
                     f"{' (too early)' if r['early'] else ''}: " + ', '.join(bits))
        L.append('')
        if ready:
            tot = sum(r['denom'] for r in ready)
            L += [f"Totals (judgeable posts): {fmt(sum(r['saves'] for r in ready), tot, 'saves')}; "
                  f"{fmt(sum(r['shares'] for r in ready), tot, 'shares')}; {fmt(sum(r['comments'] for r in ready), tot, 'comments')}", '']
            for key in ('kind', 'purpose', 'topic'):
                for num, label in (('saves', 'saves'), ('shares', 'shares')):
                    L += compare(ready, key, num, label)
            for exp in sorted({r['exp'] for r in ready if r['exp']}):
                er = [r for r in ready if r['exp'] == exp]
                L.append(f"- experiment {exp}: " + ', '.join(f"{a} {sum(r['arm'] == a for r in er)} judgeable posts" for a in sorted({r['arm'] for r in er})))
                if ch in ('tiktok', 'instagram'):
                    L += watch_compare(er)
                    L += system_decision(er, exp)
                for num, label in (('saves', 'saves'), ('shares', 'shares')):
                    L += compare(er, 'arm', num, label)
            L.append('')
    L += ['## Not measured here', '',
          '- Buffer does not return TikTok/Instagram profile visits, link-in-bio taps, retention curves, or Pinterest outbound clicks reliably; check native analytics.',
          '- Website visits come from Cloudflare Web Analytics (by path and referrer); waitlist signups by page come from D1 (`npm run list:count`). Neither is available to this script.']
    return '\n'.join(L)


if __name__ == '__main__':
    nodes = json.load(open(sys.argv[1]))
    if isinstance(nodes, dict): nodes = [e['node'] for e in nodes.get('edges', [])]
    md = report(rows(nodes, dt.datetime.now(dt.timezone.utc)))
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True); open(out, 'w').write(md); print('wrote', out)
    else:
        print(md)
