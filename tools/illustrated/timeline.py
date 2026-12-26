"""The dated timeline every spacing rule is checked against: committed history, every other pack already in the repo
(including FUTURE packs, i.e. reservations), reserve posts already used, optional live Buffer rows, and the current pack's own
posts. Built from the FINAL pack, so a swapped soundtrack, guide, passage or painting is what gets checked.

Rules for an illustrated post (elapsed days between instants):
  painting  35 days on the same channel, 5 days across channels; every painting in a story counts, and companions (the same
            place at another hour) rest as one
  guide     14 days on the same channel
  melody    10 days on the same channel, by the family of the track actually used (silent Pins exempt)
  Scripture 42 days on any channel, by overlapping verses (Psalm 23:1-3 overlaps Psalm 23:1)
Legacy posts count as history for guide and Scripture. A legacy post in the current pack that repeats an illustrated post's
verses within 42 days is also an error; legacy-only packs are never judged here (their build stays byte-identical).
"""
import datetime as dt, glob, json, os
from illustrated.checks import ref_to_verify, spec_verses

PAINT_SAME, PAINT_CROSS, GUIDE, FAMILY, SCRIPTURE = 35, 5, 14, 10, 42
PLACE = {'tiktok': 'tt', 'instagram': 'ig', 'pinterest': 'pin'}


def verses(verify):
    out = set()
    for v in verify or []:
        b, c, a, z = v[0], int(v[1]), int(v[2]), int(v[3])
        out.update((b, c, n) for n in range(a, z + 1))
    return frozenset(out)


def _collect_verify(x, acc):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == 'verify' and isinstance(v, list) and v and isinstance(v[0], list): acc.extend(v)
            elif k == 'verify' and isinstance(v, list) and len(v) == 4 and isinstance(v[0], str): acc.append(v)   # The Room's flat form
            elif k == 'ref' and isinstance(v, str) and ref_to_verify(v) and 'verify' not in x: acc.append(ref_to_verify(v))
            else: _collect_verify(v, acc)
    elif isinstance(x, list):
        for v in x: _collect_verify(v, acc)
    return acc


def arts_of(r):
    """Every painting a row shows (a story has two or three)."""
    return set(r.get('arts') or ([r['art_id']] if r.get('art_id') else []))


def spec_arts(spec, pl):
    return list(dict.fromkeys([x['art_id'] for x in (spec.get(pl) or {}).get('scenes', [])] or [spec['art_id']]))


def shares_rest(store, a, b):
    """The paintings two rows have in common, companions included."""
    A, B = arts_of(a), arts_of(b)
    return sorted(x for x in A if (store.companions(x) if store else {x}) & B)


def guide_of(link):
    return (link or '').rstrip('/').split('/')[-1].split('?')[0] or None


def media_index(pack):
    """media id → its spec, for every spec list in a pack (videos, images, carousels, payoff, lamplight, illustrated)."""
    idx = {}
    for k, v in pack.items():
        if k in ('posts', 'experiments', 'short') or not isinstance(v, list): continue
        for s in v:
            if isinstance(s, dict) and s.get('id'): idx[s['id']] = (k, s)
    return idx


def rows_for(pack, store=None, source='pack', pulled=()):
    idx, out = media_index(pack), []
    for p in pack.get('posts', []):
        if p.get('id') in pulled or not p.get('when'): continue
        kind, s = idx.get(p.get('media'), (None, {}))
        r = dict(id=p.get('id'), channel=p['channel'], when=dt.datetime.fromisoformat(p['when']), guide=guide_of(p.get('link')),
                 art_id=None, family=None, illustrated=False, source=source, verses=frozenset())
        if kind == 'illustrated':
            pl = PLACE[p['channel']]; w = s.get(pl) or {}
            r.update(illustrated=True, art_id=s['art_id'], arts=spec_arts(s, pl), layout=w.get('layout'), track=s.get('track'), guide=s.get('guide') or r['guide'],
                     family=None if pl == 'pin' or not store else store.family(s['track']),
                     verses=verses(spec_verses(s, pl)))
        elif s:
            r['verses'] = verses(_collect_verify(s, []))
        out.append(r)
    return out


def item_row(x, store, source):
    """A history row from a schedule item that carries its own painting, melody family and verses."""
    from illustrated.checks import caption_refs
    fam = None if x['channel'] == 'pinterest' else x.get('family') or (store.family(x['track']) if store and x.get('track') else None)
    return dict(id=x['id'], channel=x['channel'], when=dt.datetime.fromisoformat(x['when']), guide=x.get('guide') or guide_of(x.get('link')), art_id=x.get('art_id'), arts=x.get('arts'),
                family=fam, illustrated=bool(x.get('art_id')), layout=x.get('layout'), track=x.get('track'), source=source, verses=verses((x.get('verses') or []) + caption_refs(x.get('caption', ''))))


def history(root, store=None, exclude=None, extra=()):
    """Every committed pack except `exclude` (and the standby reserve's placeholder dates), honoring pulls recorded in its
    schedule; reserve items already used (content/schedules/reserve-used.json); plus `extra` rows (e.g. a Buffer listing)."""
    rows = []
    for f in sorted(glob.glob(os.path.join(root, 'content', 'packs', '*.json'))):
        pk = json.load(open(f)); name = pk.get('pack') or pk.get('month')
        if name == exclude or str(name).startswith('YYYY') or pk.get('reserve'): continue
        sch = os.path.join(root, 'content', 'schedules', f'{name}.json')
        pulled = {x['id'] for x in json.load(open(sch)) if x.get('pulled')} if os.path.exists(sch) else set()
        rows += rows_for(pk, store, source=f'pack {name}', pulled=pulled)
    for f in sorted(glob.glob(os.path.join(root, 'content', 'schedules', '*.json'))):   # posts recorded without a pack file
        name = os.path.basename(f)[:-5]
        if f.endswith('.writes.json') or name in ('reserve', 'reserve-used', exclude) or os.path.exists(os.path.join(root, 'content', 'packs', name + '.json')): continue
        rows += [item_row(x, store, 'schedule ' + name) for x in json.load(open(f)) if not x.get('pulled')]
    used = os.path.join(root, 'content', 'schedules', 'reserve-used.json')
    if os.path.exists(used):
        res = media_index(json.load(open(os.path.join(root, 'content', 'reserve.json'))))
        for x in json.load(open(used)):
            if x.get('pulled'): continue
            if x.get('art_id'): rows.append(item_row(x, store, 'reserve-used')); continue
            kind, s = res.get(x.get('media'), (None, {}))
            rows.append(dict(id=x['id'], channel=x['channel'], when=dt.datetime.fromisoformat(x['when']), guide=x.get('guide') or guide_of(x.get('link')),
                             art_id=None, family=None, illustrated=False, source='reserve-used', verses=verses(_collect_verify(s, []))))
    return rows + list(extra)


def spacing_errors(pack, store, root, extra=()):
    me = pack.get('pack') or pack.get('month')
    cur = rows_for(pack, store, source='this pack')
    if not any(r['illustrated'] for r in cur): return []
    allr = history(root, store, exclude=me, extra=extra) + cur
    errs = []
    for r in cur:
        for o in allr:
            if o['id'] == r['id']: continue
            gap = abs((r['when'] - o['when']).total_seconds()) / 86400
            same = o['channel'] == r['channel']; at = f"{o['id']} ({o['source']}, {o['when'].date()})"
            if r['illustrated']:
                hit = shares_rest(store, r, o)
                if hit:
                    if same and gap < PAINT_SAME: errs.append(f"{r['id']}: painting {'/'.join(hit)} also on {r['channel']} at {at}; keep {PAINT_SAME}+ days")
                    elif gap < PAINT_CROSS: errs.append(f"{r['id']}: painting {'/'.join(hit)} also at {at}; keep {PAINT_CROSS}+ days across channels")
                if same and r['guide'] and o['guide'] == r['guide'] and gap < GUIDE:
                    errs.append(f"{r['id']}: guide {r['guide']} also on {r['channel']} at {at}; keep {GUIDE}+ days")
                if same and r['family'] and o['family'] == r['family'] and gap < FAMILY:
                    errs.append(f"{r['id']}: melody family {r['family']} also on {r['channel']} at {at}; keep {FAMILY}+ days")
            if (r['illustrated'] or o['illustrated']) and r['verses'] & o['verses'] and gap < SCRIPTURE:
                errs.append(f"{r['id']}: Scripture repeats {at} within {SCRIPTURE} days")
    return sorted(set(errs))
