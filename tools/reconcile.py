"""Duplicate-safe scheduling: compare what a pack intends with what Buffer actually holds.

    python3 tools/reconcile.py build/<pack>/schedule.json buffer.json [--record content/schedules/<pack>.json]
                              [--writes content/schedules/<pack>.writes.json] [--now <ISO time of the listing>]

buffer.json: the posts Buffer holds for these channels, saved as-is from `list_posts` (statuses scheduled, sending, sent,
error, draft and needs_approval, covering at least the pack's dates; a list of nodes or the raw {edges:[...]} answer, or
several such files merged).

Identity (2026-12-15). A Buffer post IS a pack post only on strong evidence, on the same channel:
  1. its id is the buffer_id already recorded for that pack post ("recorded id"), or
  2. its first asset has the pack post's media basename ("asset"; media filenames carry the pack and post), or
  3. its full caption, normalized, equals the pack post's full caption, and that caption belongs to exactly one pack post
     and exactly one Buffer post on the channel ("time+caption" at the same minute, "caption" if Buffer's time differs:
     the post was moved, and it is never moved back).
The old weak rule (same minute + caption opening) no longer matches anything by itself. It and two other signals now
mark a pack post AMBIGUOUS instead, and an ambiguous post is never created automatically:
  - a Buffer post on the channel shares the caption opening (within 7 days) or the due minute but not the full caption
    (the owner may have edited it), or several Buffer posts or several pack posts compete for one caption;
  - an earlier create for this post was sent and its answer is unknown (write log stage "create-sent"), and the log has
    not yet confirmed absence: two listings at least 30 minutes apart, both after the create, both covering every status,
    each without any unclaimed post on that channel created after the attempt began.
A write log entry at stage "uploaded" (upload_asset done, create_post never called) or "refused" (Buffer answered with a
definitive validation error, so nothing was created) does not block a create.

Review window: with --writes holding `preview_live_at` (the time the pack's media was first fetched from GitHub Pages,
which proves its previews were live), a post whose time is earlier than preview_live_at + veto_days is not created. It is
moved to the first later default slot in the same ISO week on its channel that clears the window, has no other post that
day, keeps the weekly cap and the guide gap ("moved"), or left out and reported ("window") when none exists.

Output (JSON on stdout) and exit code:
  matched      pack post id -> {buffer_id, how}
  to_create    pack posts safe to create now (in order)
  moved        pack post id -> {from, to, why}: create it at `to` (the window move) or record Buffer's time (owner move)
  window       pack posts that cannot meet the review window this week: not created, noted in the pack's "short"
  ambiguous    pack post id -> reason: NOT created; resolved by a later listing or by the owner
  held         pack posts that once had a Buffer id that is gone: never recreated (the owner may have pulled it)
  duplicates   pack post id -> extra Buffer ids, only when every copy matched on strong evidence: delete the extras
  suspect      pack post id -> Buffer ids that look like copies on weak evidence only: reported, never deleted
  retired      pack posts in a retired look (galaxy, drawn scenes) dated after the switch: never created, by any run
  past         posts whose time is gone or under an hour away: never created
  blocked      why nothing may be created at all (no preview_live_at in the write log)
  exit 0 = consistent, 3 = deletable duplicates (resolve before creating anything), 6 = blocked
"""
import datetime as dt, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIRM_GAP = dt.timedelta(minutes=30)
NEAR = dt.timedelta(days=7)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build import retired_look as retired  # noqa: E402  the one look rule


def nodes_from(path):
    """Posts from a saved list_posts answer, in any shape the connector saves: a list of posts, {"edges": [{"node": ...}]}, the raw
    answer around it, or a list holding that object and a rate-limit object. Anything else stops the run: a listing that can't be
    read must never look like an empty queue."""
    def walk(x):
        if isinstance(x, dict):
            if 'edges' in x: return [e['node'] for e in x['edges']]
            if 'id' in x and ('channelService' in x or 'dueAt' in x): return [x]
            for k in ('posts', 'nodes', 'data', 'result'):
                if k in x: return walk(x[k])
            if set(x) <= {'rateLimit', 'credits', 'pageInfo'}: return []
        if isinstance(x, list): return [n for y in x for n in walk(y)]
        raise SystemExit(f'{path}: not a Buffer listing (unexpected {type(x).__name__}); stop, nothing was planned')
    with open(path) as f: raw = json.load(f)
    out = walk(raw)
    if any(not n.get('id') for n in out): raise SystemExit(f'{path}: a post without an id; stop')
    more = [y for y in (raw if isinstance(raw, list) else [raw]) if isinstance(y, dict) and (y.get('pageInfo') or {}).get('hasNextPage')]
    if more: raise SystemExit(f'{path}: the listing has more pages; list them all first')
    return out


def base(u):
    return os.path.basename((u or '').split('?')[0])


def assets_of(node):
    return [base(a.get('source') or (a.get('image') or {}).get('url') or (a.get('video') or {}).get('url')) for a in node.get('assets') or []]


def first_asset(item):
    return base(item['url'] if item.get('url') else item['images'][0]['url'])


def norm(text):
    return re.sub(r'\W+', ' ', (text or '').lower()).strip()


def opening(text):
    return norm(text)[:60].strip()


def t(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(dt.timezone.utc)


def minute(iso):
    return t(iso).strftime('%Y-%m-%dT%H:%M')


def reconcile(items, nodes, writes=None, now=None, cadence=None, need_window=False):
    writes = writes or {}
    log = writes.get('intents', {})
    by_id = {n['id']: n for n in nodes}
    out = {'matched': {}, 'to_create': [], 'moved': {}, 'window': [], 'ambiguous': {}, 'held': [], 'duplicates': {}, 'suspect': {}, 'retired': []}
    # an id in the write log is a recorded id too: a run may have died before copying it into the schedule
    items = [dict(it, buffer_id=log[it['id']]['buffer_id']) if not it.get('buffer_id') and (log.get(it['id']) or {}).get('buffer_id') else it for it in items]
    live = [dict(it) for it in items if not it.get('pulled')]

    # caption ownership: a full caption counts as identity only when one pack post and one Buffer post (per channel) hold it
    cap_items, cap_nodes = {}, {}
    for it in live: cap_items.setdefault((it['channel'], norm(it.get('caption'))), []).append(it['id'])
    for n in nodes: cap_nodes.setdefault((n.get('channelService'), norm(n.get('text'))), []).append(n['id'])

    strong = {}
    for it in live:
        ch, hits = it['channel'], []
        if it.get('buffer_id') and it['buffer_id'] in by_id: hits.append((it['buffer_id'], 'recorded id'))
        fa = first_asset(it)
        for n in nodes:
            if n.get('channelService') != ch or any(h[0] == n['id'] for h in hits): continue
            a = assets_of(n)
            if a and a[0] == fa: hits.append((n['id'], 'asset'))
        key = (ch, norm(it.get('caption')))
        if key[1] and len(cap_items.get(key, [])) == 1 and len(cap_nodes.get(key, [])) == 1:
            for nid in cap_nodes[key]:
                if any(h[0] == nid for h in hits): continue
                n = by_id[nid]
                same = n.get('dueAt') and minute(n['dueAt']) == minute(it['when'])
                hits.append((nid, 'time+caption' if same else 'caption'))
        strong[it['id']] = hits

    claimed = {h[0] for hs in strong.values() for h in hs}
    for it in live:
        hits, ch = strong[it['id']], it['channel']
        if hits:
            keep = next((h for h in hits if h[1] == 'recorded id'), None) or min(hits, key=lambda h: by_id[h[0]].get('createdAt', ''))
            out['matched'][it['id']] = {'buffer_id': keep[0], 'how': keep[1]}
            extra = [h[0] for h in hits if h[0] != keep[0]]
            if extra: out['duplicates'][it['id']] = extra
            n = by_id[keep[0]]
            if n.get('dueAt') and minute(n['dueAt']) != minute(it['when']):
                out['moved'][it['id']] = {'from': it['when'], 'to': n['dueAt'], 'why': 'Buffer holds a different time (owner or Buffer moved it); recorded, never moved back'}
            continue
        if it.get('buffer_id') or (log.get(it['id']) or {}).get('stage') == 'created':   # it existed once; the owner may have pulled it
            out['held'].append(it['id']); continue
        # weak signals: unclaimed posts on this channel that might be this one
        weak = []
        for n in nodes:
            if n.get('channelService') != ch or n['id'] in claimed or not n.get('dueAt'): continue
            near = abs(t(n['dueAt']) - t(it['when'])) <= NEAR
            if near and opening(n.get('text')) and opening(n.get('text')) == opening(it.get('caption')):
                weak.append((n['id'], 'same caption opening, different full caption'))
            elif minute(n['dueAt']) == minute(it['when']) and norm(n.get('text')) != norm(it.get('caption')) and opening(n.get('text'))[:25] == opening(it.get('caption'))[:25]:
                weak.append((n['id'], 'same minute, similar caption'))
        key = (ch, norm(it.get('caption')))
        if len(cap_items.get(key, [])) > 1 and cap_nodes.get(key):
            out['ambiguous'][it['id']] = f'{len(cap_items[key])} pack posts share this caption and Buffer holds {len(cap_nodes[key])} post(s) with it'; continue
        if len(cap_nodes.get(key, [])) > 1:
            out['ambiguous'][it['id']] = f'{len(cap_nodes[key])} Buffer posts hold this exact caption'
            out['suspect'][it['id']] = cap_nodes[key]; continue
        if weak:
            out['ambiguous'][it['id']] = '; '.join(f'{nid}: {why}' for nid, why in weak); continue
        w = log.get(it['id'])
        if w and w.get('stage') == 'create-sent':
            began = t(w['at'])
            fresh = [n['id'] for n in nodes if n.get('channelService') == ch and n['id'] not in claimed and n.get('createdAt') and t(n['createdAt']) >= began - dt.timedelta(minutes=5)]
            checks = sorted(t(x) for x in w.get('absent_checks', []) if t(x) > began)
            confirmed = len(checks) >= 2 and checks[-1] - checks[0] >= CONFIRM_GAP
            if fresh:
                out['ambiguous'][it['id']] = f'a create was sent at {w["at"]} with no answer, and unexplained post(s) appeared since: {", ".join(fresh)}'; continue
            if not confirmed:
                out['ambiguous'][it['id']] = f'a create was sent at {w["at"]} with no answer; absence not yet confirmed ({len(checks)} of 2 listings, 30+ minutes apart)'; continue
        if retired(it):
            out['retired'].append(it['id']); continue
        out['to_create'].append(it['id'])

    # nothing is created in the past, or no backup on top of a post that already holds its minute
    out['past'] = []
    for iid in list(out['to_create']):
        it = next(x for x in live if x['id'] == iid)
        if now and t(it['when']) < t(now) + dt.timedelta(hours=1) and not (writes.get('preview_live_at') and need_window): out['past'].append(iid); out['to_create'].remove(iid)
        elif it.get('reserve_id') and any(n.get('channelService') == it['channel'] and n.get('dueAt') and minute(n['dueAt']) == minute(it['when']) for n in nodes):
            out['ambiguous'][iid] = 'another post already holds this minute on the channel'; out['to_create'].remove(iid)

    # review window, measured from when the previews were actually live
    pl = writes.get('preview_live_at')
    if need_window and not pl and out['to_create']:
        out['blocked'] = 'the write log has no preview_live_at, so the five-day review window cannot be checked: set it, then run again'; out['to_create'] = []
    if pl and out['to_create']:
        cad = cadence or json.load(open(os.path.join(ROOT, 'content', 'cadence.json')))
        earliest = t(pl) + dt.timedelta(days=cad.get('veto_days', 5))
        keep = []
        for iid in out['to_create']:
            it = next(x for x in live if x['id'] == iid)
            if t(it['when']) >= earliest: keep.append(iid); continue
            slot = next_slot(it, live, nodes, cad, earliest)
            if slot:
                out['moved'][iid] = {'from': it['when'], 'to': slot, 'why': f'review window: previews live {pl}, earliest {earliest.isoformat(timespec="minutes")}'}
                if it.get('experiment'): out['moved'][iid]['leaves_test'] = f"{it['experiment']['name']}: its weekday changed, so it is created without the test tag and its pair is not read"
                it['when'] = slot; keep.append(iid)   # the next moved post must see this day as taken
            else:
                out['window'].append(iid)
        out['to_create'] = keep
    if now:   # after any move, still nothing in the past
        late = [i for i in out['to_create'] if t(next(x for x in live if x['id'] == i)['when']) < t(now) + dt.timedelta(hours=1)]
        out['past'] += late; out['to_create'] = [i for i in out['to_create'] if i not in late]
    return out


def looks_empty(nodes, now=None, channel=None):
    """Channels whose listing holds none of the posts we know are scheduled there: an incomplete listing, never proof of an empty queue."""
    import glob
    now = now or dt.datetime.now(dt.timezone.utc); have = {n['id'] for n in nodes}; want = {}
    for f in glob.glob(os.path.join(ROOT, 'content', 'schedules', '*.json')):
        if f.endswith('.writes.json') or os.path.basename(f) == 'reserve.json': continue
        with open(f) as h:
            for p in json.load(h):
                if p.get('buffer_id') and not p.get('pulled') and t(p['when']) > now: want.setdefault(p['channel'], set()).add(p['buffer_id'])
    return sorted(c for c, ids in want.items() if len(ids) >= 2 and not ids & have)


def day_ok(it, day):
    """May this painting run on this day (weekday, season)? Without the store, only posts free of date rules can be moved."""
    s = os.environ.get('WR_ART_STORE')
    if not it.get('art_id'): return True
    if not s or not os.path.isdir(s): return not it.get('days_ruled')
    from illustrated.store import open_store
    from illustrated.eligibility import eligible
    st = open_store(s)
    known = [a for a in (it.get('arts') or [it['art_id']]) if st and a in st.register]
    return not known or all(eligible(st, a, day.isoformat(), it['channel'], care_ok=True, manual=True, beside=it.get('arts') or [])[0] for a in known)


def next_slot(it, items, nodes, cad, earliest):
    """First later default slot in the same ISO week (America/Chicago) on the item's channel: clears the window, no other
    post that day on the channel, weekly cap kept, guide gap kept."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(cad.get('timezone', 'America/Chicago'))
    ch = it['channel']; conf = cad['channels'][ch]
    when = t(it['when']).astimezone(tz)
    hh, mm = map(int, conf['time'].split(':'))
    week = when.isocalendar()[:2]
    def day_of(iso): return t(iso).astimezone(tz).date()
    taken = {day_of(x['when']) for x in items if x['channel'] == ch and x['id'] != it['id']}
    taken |= {day_of(n['dueAt']) for n in nodes if n.get('channelService') == ch and n.get('dueAt')}
    in_week = [x for x in items if x['channel'] == ch and t(x['when']).astimezone(tz).isocalendar()[:2] == week]
    gap = cad.get('guide_gap_days', 14)
    for d in range(1, 7):
        day = (when + dt.timedelta(days=d)).date()
        cand = dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
        if cand.isocalendar()[:2] != week: break
        if cand < earliest or day in taken or not day_ok(it, cand): continue
        if len(in_week) > conf['per_week']: return None
        g = it.get('guide')
        if g and any(x.get('guide') == g and x['id'] != it['id'] and x['channel'] == ch and abs((t(x['when']) - cand).total_seconds()) < gap * 86400 for x in items):
            continue
        return cand.isoformat()
    return None


def record(sched_path, result):
    """Write matched Buffer ids (and the time Buffer holds) into the committed schedule; never removes a recorded id."""
    items = json.load(open(sched_path))
    for it in items:
        m = result['matched'].get(it['id'])
        if m and not it.get('buffer_id'): it['buffer_id'] = m['buffer_id']
        mv = result['moved'].get(it['id'])
        if mv and m:
            it.setdefault('planned_when', it['when']); moved_day = dt.datetime.fromisoformat(it['when']).date() != t(mv['to']).astimezone(__import__('zoneinfo').ZoneInfo('America/Chicago')).date()
            it['when'] = t(mv['to']).astimezone(__import__('zoneinfo').ZoneInfo('America/Chicago')).isoformat()   # what Buffer holds is the truth later weeks space from
            if it.get('experiment') and moved_day:
                it['left_test'] = it.pop('experiment'); it['fallback'] = 'published on another day than its test slot, so it is not read in the test'
    json.dump(items, open(sched_path, 'w'), indent=1, ensure_ascii=False)


def note_absence(writes_path, result, now):
    """After a listing, add `now` as an absence check to every create-sent entry that stayed unmatched without fresh posts."""
    if not now or not os.path.exists(writes_path): return
    with open(writes_path) as f: w = json.load(f)
    for iid, e in w.get('intents', {}).items():
        if e.get('stage') == 'create-sent' and iid not in result['matched'] and 'unexplained' not in result['ambiguous'].get(iid, ''):
            e.setdefault('absent_checks', [])
            if now not in e['absent_checks']: e['absent_checks'].append(now)
        if iid in result['matched']: e['stage'] = 'created'; e['buffer_id'] = result['matched'][iid]['buffer_id']
    with open(writes_path, 'w') as f: json.dump(w, f, indent=1)


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


if __name__ == '__main__':
    items = json.load(open(sys.argv[1]))
    flags = {arg(f) for f in ('--record', '--writes', '--now')}
    nodes = []
    for p in [a for a in sys.argv[2:] if not a.startswith('--') and a not in flags]:
        nodes += nodes_from(p)
    sp, wp, now = arg('--record'), arg('--writes'), arg('--now')
    if sp and os.path.exists(sp):     # carry recorded ids from the committed schedule (the build's copy may predate them)
        rec = {x['id']: x for x in json.load(open(sp))}
        for it in items:
            for k in ('buffer_id', 'pulled'):
                if rec.get(it['id'], {}).get(k): it[k] = rec[it['id']][k]
    writes = json.load(open(wp)) if wp and os.path.exists(wp) else {}
    gone = looks_empty(nodes, t(now) if now else None)
    if gone: raise SystemExit(f"the listing holds none of the posts we know are scheduled on {', '.join(gone)}: list every channel again. Nothing was planned or recorded.")
    res = reconcile(items, nodes, writes, now, need_window=bool(wp) and 'reserve-used' not in wp)
    import disclosure
    res['ai_label'] = {it['id']: disclosure.fields(it) for it in items if it['id'] in res['to_create'] and disclosure.fields(it)}   # send exactly this
    if sp: record(sp, res)
    if wp: note_absence(wp, res, now)
    print(json.dumps(res, indent=1))
    if res.get('blocked'): print(res['blocked'], file=sys.stderr)
    sys.exit(3 if res['duplicates'] else 6 if res.get('blocked') else 0)
