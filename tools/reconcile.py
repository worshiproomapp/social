"""Duplicate-safe scheduling: compare what a pack intends with what Buffer actually holds.

    python3 tools/reconcile.py build/<pack>/schedule.json buffer.json [--record content/schedules/<pack>.json]

buffer.json: the posts Buffer holds for these channels, saved as-is from `list_posts` (status scheduled AND sent,
covering at least the pack's dates; a list of nodes or the raw {edges:[...]} answer, or several such files merged).

A post's durable identity is its own media: the asset URL basename on its channel (media filenames carry the pack
and post, e.g. media/2026-W51/r-psalm-23-1-ig.mp4). A Buffer post matches a pack post when
  1. its id is the buffer_id already recorded for that pack post, or
  2. same channel and the same first asset basename, or
  3. (Buffer re-hosts some media after publishing) same channel, same due minute AND the same caption opening.
A time match alone never counts.

Output (JSON on stdout) and exit code:
  matched      pack post id -> Buffer id (and how it matched)
  to_create    pack posts with no Buffer post: safe to create
  held         pack posts that once had a Buffer id that is gone: NEVER recreated automatically
               (the owner may have pulled it, "pull #N"); reported instead
  duplicates   pack posts matched by more than one Buffer post: delete the extras (newest first) after checking
  exit 0 = consistent, 3 = duplicates found (resolve before creating anything)

The weekly run calls this before every create_post, and again after any create_post whose answer was an error, a
timeout, or anything ambiguous, so a create that succeeded but lost its answer is found instead of repeated.
"""
import json, os, re, sys


def nodes_from(path):
    d = json.load(open(path))
    if isinstance(d, dict): d = [e.get('node', e) for e in d.get('edges', [])]
    return [n.get('node', n) for n in d]


def base(u):
    return os.path.basename((u or '').split('?')[0])


def assets_of(node):
    return [base(a.get('source') or (a.get('image') or {}).get('url') or (a.get('video') or {}).get('url')) for a in node.get('assets') or []]


def first_asset(item):
    return base(item['url'] if item.get('url') else item['images'][0]['url'])


def opening(text):
    return re.sub(r'\W+', ' ', (text or '').lower())[:60].strip()


def minute(iso):
    import datetime as dt
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M')


def reconcile(items, nodes):
    by_id = {n['id']: n for n in nodes}
    out = {'matched': {}, 'to_create': [], 'held': [], 'duplicates': {}}
    for it in items:
        ch = it['channel']
        hits = []
        if it.get('buffer_id') and it['buffer_id'] in by_id: hits.append((it['buffer_id'], 'recorded id'))
        fa = first_asset(it)
        for n in nodes:
            if n.get('channelService') != ch or any(h[0] == n['id'] for h in hits): continue
            a = assets_of(n)
            if a and a[0] == fa: hits.append((n['id'], 'asset'))
            elif n.get('dueAt') and minute(n['dueAt']) == minute(it['when']) and opening(n.get('text')) == opening(it.get('caption')):
                hits.append((n['id'], 'time+caption'))
        if it.get('pulled'):
            continue
        if not hits:
            (out['held'] if it.get('buffer_id') else out['to_create']).append(it['id'])
        elif len(hits) == 1:
            out['matched'][it['id']] = {'buffer_id': hits[0][0], 'how': hits[0][1]}
        else:
            keep = next((h for h in hits if h[1] == 'recorded id'), None) or min(hits, key=lambda h: by_id[h[0]].get('createdAt', ''))
            out['matched'][it['id']] = {'buffer_id': keep[0], 'how': keep[1]}
            out['duplicates'][it['id']] = [h[0] for h in hits if h[0] != keep[0]]
    return out


def record(sched_path, result):
    """Write matched Buffer ids into the committed schedule (never removes a recorded id)."""
    items = json.load(open(sched_path))
    for it in items:
        m = result['matched'].get(it['id'])
        if m and not it.get('buffer_id'): it['buffer_id'] = m['buffer_id']
    json.dump(items, open(sched_path, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    items = json.load(open(sys.argv[1]))
    nodes = []
    for p in [a for a in sys.argv[2:] if not a.startswith('--') and a != (sys.argv[sys.argv.index('--record') + 1] if '--record' in sys.argv else None)]:
        nodes += nodes_from(p)
    # carry recorded ids from the committed schedule (the build's copy may predate them)
    if '--record' in sys.argv:
        sp = sys.argv[sys.argv.index('--record') + 1]
        if os.path.exists(sp):
            rec = {x['id']: x for x in json.load(open(sp))}
            for it in items:
                for k in ('buffer_id', 'pulled'):
                    if rec.get(it['id'], {}).get(k): it[k] = rec[it['id']][k]
    res = reconcile(items, nodes)
    if '--record' in sys.argv: record(sys.argv[sys.argv.index('--record') + 1], res)
    print(json.dumps(res, indent=1))
    sys.exit(3 if res['duplicates'] else 0)
