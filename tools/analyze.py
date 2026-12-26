"""Performance analysis with denominators and sample-size rules.

    python3 tools/analyze.py <listing.json> [--out <store>/analytics/reports/<date>.md]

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
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json'))):
        if f.endswith('.writes.json'): continue  # write logs (CLAUDE.md step 8) are not schedules
        for p in json.load(open(f)):
            if p.get('pulled'): continue
            if p.get('buffer_id'): idx[p['buffer_id']] = p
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
        p = sched.get(n['id']) or next((sched[(ch, os.path.basename(s))] for s in src if (ch, os.path.basename(s)) in sched), None)
        if p is None and n.get('dueAt'): p = sched.get((ch, _utc(n['dueAt'])), {})
        p = p or {}
        sent = dt.datetime.fromisoformat((n.get('sentAt') or n['dueAt']).replace('Z', '+00:00'))
        age = (now - sent).total_seconds() / 86400
        kind = p.get('kind') or ('video' if any(s.endswith('.mp4') for s in src) else ('carousel' if len(src) > 1 else 'image'))
        denom = metric(n, 'impressions') if ch == 'pinterest' else (metric(n, 'reach') or metric(n, 'views'))  # TikTok sometimes reports reach 0 with views > 0
        out.append(dict(id=p.get('id', n['id']), channel=ch, kind=kind, purpose=p.get('purpose', '?'), topic=p.get('guide', '?'),
                        arm=(p.get('experiment') or {}).get('arm'), pair=p.get('pair'), theme=p.get('theme'), job=p.get('job'), exp=(p.get('experiment') or {}).get('name'),
                        sent=sent.date().isoformat(), age=round(age, 1), early=age < TOO_EARLY.get(ch, 3),
                        denom=denom or 0, saves=metric(n, 'saves') or 0, shares=metric(n, 'shares') or 0,
                        na={k for k, m in (('saves', ('saves',)), ('shares', ('shares',)), ('comments', ('comments',)), ('likes', ('reactions', 'likes'))) if metric(n, *m) is None},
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


PAIR_RULES = {'ig-layout': ('room', 'immersive'), 'ig-identity': ('room', 'painted'), 'ig-rotation': ('room', 'painted')}   # two new systems, neither is a control (content/experiments.json)


def pair_decision(er, exp, first_read=None):
    """The registered two-sided rule for ig-layout (and the never-started ig-identity). Reach: 6+ Reels and 300+ reach per arm; median AND pooled reach 1.5x, the
    pooled lead still 1.5x without each arm's biggest Reel, ahead in 6+ of the pairs, watch seconds no more than 20% lower.
    Response (likes+comments+saves+shares per 100 reached) is judged separately. `first_read` maps a post id to its first
    3+ day reading, so every Reel is read once at a comparable age."""
    if exp not in PAIR_RULES: return []
    arms = PAIR_RULES[exp]; first_read = first_read or {}
    A = {a: [dict(r, **first_read.get(r['id'], {})) for r in er if r['arm'] == a] for a in arms}
    act = lambda r: sum(r[k] or 0 for k in ('likes', 'comments', 'saves', 'shares'))
    L = [f"- decision rule for {exp} ({arms[0]} vs {arms[1]}, two-sided; neither is the old look):"]; S = {}
    for a in arms:
        v = A[a]
        if not v: L.append(f'  - {a}: no judgeable Reels yet'); S[a] = None; continue
        reach = [r['denom'] for r in v]; w = [r['watch'] for r in v if r['watch'] is not None]; d = sum(reach); n = sum(map(act, v))
        S[a] = dict(n=len(v), reach=d, med=_med(reach), mean=d / len(v), loo=(d - max(reach)) / (len(v) - 1) if len(v) > 1 else None,
                    watch=sum(w) / len(w) if w else None, act=n, rate=rate(n, d))
        s = S[a]; tot = lambda k: sum(r[k] or 0 for r in v); fo = [r['follows'] for r in v if r['follows'] is not None]
        L.append(f"  - {a}: {s['n']} Reels, {d} reach (median {s['med']:.0f}, range {min(reach)}-{max(reach)}); "
                 + (f"avg watch {s['watch']:.2f} s; " if w else 'avg watch n/a; ')
                 + f"engagement {fmt(n, d, 'actions')} (likes {tot('likes')}, comments {tot('comments')}, saves {tot('saves')}, shares {tot('shares')}); "
                 + (f"follows {sum(fo)} (reported on {len(fo)} of {len(v)})" if fo else 'follows not reported by Buffer'))
    a, b = arms
    if not (S[a] and S[b]): L.append('  - verdict: INSUFFICIENT EVIDENCE (one arm has no judgeable Reels)'); return L
    P = defaultdict(dict)
    for x in arms:
        for r in A[x]:
            if r.get('pair'): P[r['pair']][x] = r['denom']
    full = [p for p in P.values() if len(p) == 2]; ahead = {a: sum(p[a] > p[b] for p in full), b: sum(p[b] > p[a] for p in full)}
    L.append(f"  - complete pairs: {len(full)}; ahead on reach: {a} {ahead[a]}, {b} {ahead[b]}")
    if any(S[x]['n'] < 6 or S[x]['reach'] < MIN_DENOM for x in arms):
        L.append(f'  - reach verdict: INSUFFICIENT EVIDENCE (needs 6+ Reels and {MIN_DENOM}+ reach per arm). Any gap above is a description, not a result.')
    else:
        lead = None
        for t, c in ((a, b), (b, a)):
            T, C = S[t], S[c]
            watch_ok = T['watch'] is not None and C['watch'] is not None and T['watch'] >= .8 * C['watch']
            if T['med'] >= RATIO * C['med'] and T['mean'] >= RATIO * C['mean'] and T['loo'] >= RATIO * C['loo'] and ahead[t] >= 6 and watch_ok: lead = t
        L.append('  - reach verdict: ' + (f'PRELIMINARY LEAD for {lead} (replicate, or the owner decides, before adopting)' if lead else 'NO CLEAR DIFFERENCE'))
    hi, lo = sorted(arms, key=lambda x: -(S[x]['rate'] or 0))
    if any(S[x]['reach'] < MIN_DENOM for x in arms) or S[lo]['act'] < 3 or S[hi]['act'] < 10:
        L.append('  - response verdict: INSUFFICIENT EVIDENCE (needs 300+ reach per arm, 10+ actions in the leader and 3+ in the other); counts only')
    else:
        k = S[hi]['rate'] / S[lo]['rate']
        L.append(f"  - response verdict: " + (f'PRELIMINARY LEAD for {hi} ({k:.1f}x engagement per 100 reached)' if k >= RATIO else f'NO CLEAR DIFFERENCE ({k:.1f}x)'))
    return L


def story_decision(er, exp='tt-story', reads=None, day=14):
    """The registered rule for tt-story (one painting against a story, both 18 s). Primary: shares per 100 reached at day 14.
    `reads`: post id -> its day-14 reading (tools/readings.py). Films without that reading are named and left out, never guessed."""
    if exp != 'tt-story': return []
    if reads is None:
        import readings as RD
        reads = {p['id']: p['day'][day] for p in RD.readings().values() if p['day'].get(day)}
    names = {'immersive': 'one painting', 'story': 'story'}; A = {a: [dict(r, **{k: reads[r['id']][k] for k in ('reach', 'watch', 'shares', 'likes', 'comments')}) for r in er if r['arm'] == a and r['id'] in reads] for a in names}
    L = [f'- decision rule for {exp} (day {day} readings; saves and follows are not available for TikTok):']; S = {}
    for a, v in A.items():
        n, d, sh, w = len(v), sum(r['reach'] or 0 for r in v), sum(r['shares'] or 0 for r in v), [r['watch'] for r in v if r['watch']]
        S[a] = dict(n=n, d=d, sh=sh, w=_med(w)); miss = [r['id'] for r in er if r['arm'] == a and r['id'] not in reads]
        L.append(f"  - {names[a]}: {n} films, {fmt(int(sh), int(d), 'shares')}; median watch {'n/a' if S[a]['w'] is None else format(S[a]['w'], '.2f') + ' s'}; likes {sum(r['likes'] or 0 for r in v):.0f}, comments {sum(r['comments'] or 0 for r in v):.0f}" + (f"; no day-{day} reading yet: {', '.join(miss)}" if miss else ''))
    P = defaultdict(dict)
    for a in A:
        for r in A[a]:
            if r.get('pair') and r['watch']: P[r['pair']][a] = r['watch']
    full = [p for p in P.values() if len(p) == 2]
    if any(S[a]['n'] < 6 or S[a]['d'] < MIN_DENOM for a in S): return L + [f'  - verdict: INSUFFICIENT EVIDENCE (needs 6+ films and {MIN_DENOM}+ reach per arm at day {day})']
    hi, lo = sorted(S, key=lambda a: -S[a]['sh'] / S[a]['d']); rh, rl = S[hi]['sh'] / S[hi]['d'], S[lo]['sh'] / S[lo]['d']
    if S[hi]['sh'] >= 10 and S[hi]['sh'] - S[lo]['sh'] >= 5:
        top = max(A[hi], key=lambda r: r['shares'] or 0); loo = (S[hi]['sh'] - top['shares']) / max(1, S[hi]['d'] - top['reach']); ok = S[hi]['w'] and S[lo]['w'] and S[hi]['w'] >= .9 * S[lo]['w']
        # one film can never be the lead
        if rh >= RATIO * rl and loo >= RATIO * rl and S[hi]['sh'] - top['shares'] >= 5 and ok: return L + [f'  - verdict: PRELIMINARY LEAD for {names[hi]} on shares (repeat with 8 new pairs before adopting)']
        L.append('  - shares verdict: NO CLEAR DIFFERENCE')
    else: L.append('  - shares verdict: INSUFFICIENT EVIDENCE (needs 10+ shares in the leading arm and 5+ more than the other); counts only')
    if S['story']['w'] and S['immersive']['w']:
        up = max(S, key=lambda a: S[a]['w']); dn = min(S, key=lambda a: S[a]['w']); ahead = sum(p[up] > p[dn] for p in full)
        L.append(f"  - watch time: {names[up]} {S[up]['w'] / S[dn]['w']:.2f}x, ahead in {ahead} of {len(full)} pairs: " + ('WATCH SIGNAL (a reason to repeat the test, not a win)' if S[up]['w'] >= 1.25 * S[dn]['w'] and ahead >= 6 else 'no clear difference'))
    return L


def rotation_blocks(er, exp, first_read=None, plan=None):
    """An open-ended rotation is read in separate four-week blocks from its start_week, never pooled with each other or with the
    experiment before it. Returns the lines for each block."""
    if plan is None:
        reg = json.load(open(os.path.join(ROOT, 'content', 'experiments.json')))['experiments']
        plan = next((e for e in reg if e['name'] == exp), {})
    if not (plan.get('weekday_plan') or {}).get('repeat') or not plan.get('start_week'): return None
    y, w = plan['start_week'].split('-W'); first = dt.date.fromisocalendar(int(y), int(w), 1); size = len(plan['weekday_plan']['order'])
    blocks = defaultdict(list)
    for r in er: blocks[(dt.date.fromisoformat(r['sent']) - first).days // (7 * size)].append(r)
    L = []
    for b in sorted(blocks):
        a = first + dt.timedelta(weeks=b * size)
        L.append(f"- {exp} block {b + 1} ({a.isoformat()} to {(a + dt.timedelta(days=7 * size - 1)).isoformat()}; its own result, not pooled):")
        L += pair_decision(blocks[b], exp, first_read)[1:]
    return L


def first_reads(path=None):
    """post id -> its day-3 reading: the one closest to 3.0 days among those taken 2 to 5 days after publishing, the same rule for both arms
    (tools/readings.py). Changed 2026-12-25, before the first ig-layout post, when daily collection replaced the Wednesday-only snapshots."""
    import csv
    path = path or __import__('private').home('ledger.csv'); best = {}
    if not os.path.exists(path): return {}
    num = lambda v: None if v in (None, '') else float(v)
    for r in csv.DictReader(open(path)):
        try: age = float(r['age_days'])
        except (KeyError, ValueError, TypeError): continue
        if not r['post_id'] or not 2 <= age <= 5: continue
        if r['post_id'] not in best or abs(age - 3) < abs(best[r['post_id']][0] - 3):
            best[r['post_id']] = (age, dict(denom=int(num(r['reach']) or num(r['views']) or 0), watch=num(r['averageTimeWatched']), follows=num(r['follows']),
                                            likes=int(num(r['reactions']) or 0), **{k: int(num(r[k]) or 0) for k in ('comments', 'saves', 'shares')}))
    return {k: v[1] for k, v in best.items()}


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
            bits = [f"{r['denom']} {den}"] + [f"{k} {'n/a' if k in r.get('na', ()) else r[k]}" for k in ('saves', 'shares', 'comments', 'likes')] if len(r.get('na', ())) < 4 else ['no numbers from Buffer yet']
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
            given = lambda k: [r for r in ready if k not in r.get('na', ())]   # a metric this network never returns is n/a, not 0
            L += ['Totals (judgeable posts): ' + '; '.join(fmt(sum(r[k] for r in given(k)), sum(r['denom'] for r in given(k)), k) if given(k) else f'{k} n/a' for k in ('saves', 'shares', 'comments')), '']
            for key in ('kind', 'purpose', 'topic') + (('job',) if any(r.get('job') for r in ready) else ()):
                for num, label in [(k, k) for k in ('saves', 'shares') if given(k)]:
                    L += compare(ready, key, num, label)
            for exp in sorted({r['exp'] for r in ready if r['exp']}):
                er = [r for r in ready if r['exp'] == exp]
                L.append(f"- experiment {exp}: " + ', '.join(f"{a} {sum(r['arm'] == a for r in er)} judgeable posts" for a in sorted({r['arm'] for r in er})))
                if ch in ('tiktok', 'instagram'):
                    L += watch_compare(er)
                    L += system_decision(er, exp)
                    L += story_decision(er, exp)
                    fr = first_reads(); L += rotation_blocks(er, exp, fr) or pair_decision(er, exp, fr)
                for num, label in [(k, k) for k in ('saves', 'shares') if given(k)]:
                    L += compare(er, 'arm', num, label)
            L.append('')
    if any(r['exp'] in PAIR_RULES for r in rs):
        L += ['## Creative read (the weekly run writes this by looking at the posts; hypotheses, never findings)', '', 'TODO', '']
    L += ['## Not measured here', '',
          '- Buffer does not return TikTok/Instagram profile visits, link-in-bio taps, retention curves, or Pinterest outbound clicks reliably; check native analytics.',
          '- Website visits come from Cloudflare Web Analytics (by path and referrer); waitlist signups by page come from D1 (`npm run list:count`). Neither is available to this script.']
    return '\n'.join(L)


if __name__ == '__main__':
    from reconcile import nodes_from
    nodes = nodes_from(sys.argv[1])   # every shape the connector saves
    md = report(rows(nodes, dt.datetime.now(dt.timezone.utc)))
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
    if out:
        import private; open(private.out(out), 'w').write(md); print('wrote', out)
    else:
        print(md)
